import logging
import re
import secrets
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Protocol

from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Usuario

log = logging.getLogger(__name__)

VALIDADE_CODIGO = timedelta(minutes=10)
MAX_TENTATIVAS_ERRADAS = 5
JANELA_TENTATIVAS = timedelta(minutes=10)
TENTATIVAS_DE_SORTEIO = 5

RESPOSTA_SEM_CODIGO = (
    "Oi! Para receber os alertas de vagas aqui, abra a página Perfil do Monitor de Vagas, "
    'clique em "Gerar código" e mande para mim: /start seguido do código '
    "(exemplo: /start 123456)."
)
RESPOSTA_VINCULADO = (
    "Pronto! Este Telegram está conectado à sua conta do Monitor de Vagas. "
    "As vagas que combinarem com o seu perfil vão chegar aqui."
)
RESPOSTA_EXPIRADO = (
    "Esse código expirou (ele vale 10 minutos). Gere outro na página Perfil e mande de novo."
)
RESPOSTA_INVALIDO = "Não achei esse código. Confira os 6 dígitos na página Perfil e tente de novo."
RESPOSTA_MUITAS_TENTATIVAS = (
    "Muitas tentativas com código errado. Espere 10 minutos, gere um código novo e tente de novo."
)

_COMANDO = re.compile(r"^/start(?:@\w+)?(?:\s+(\S+))?\s*$", re.IGNORECASE)
_SEIS_DIGITOS = re.compile(r"^\d{6}$")


class ClienteDoBot(Protocol):
    def atualizacoes(self, offset: int | None = None) -> list[dict]: ...

    def enviar(self, chat_id: int | str, texto: str) -> None: ...


@dataclass(frozen=True)
class Mensagem:
    update_id: int
    chat_id: int
    texto: str


def agora_utc() -> datetime:
    return datetime.now(UTC)


def sortear_codigo() -> str:
    return f"{secrets.randbelow(10**6):06d}"


def codigo_da_mensagem(texto: str) -> str | None:
    texto = texto.strip()
    if _SEIS_DIGITOS.match(texto):
        return texto
    comando = _COMANDO.match(texto)
    if comando is None or comando.group(1) is None:
        return None
    return comando.group(1)


def ler_mensagem(update: dict) -> Mensagem | None:
    mensagem = update.get("message")
    if not isinstance(mensagem, dict):
        return None
    chat = mensagem.get("chat") or {}
    texto = mensagem.get("text")
    if chat.get("type") != "private" or not isinstance(texto, str):
        return None
    return Mensagem(update_id=update["update_id"], chat_id=int(chat["id"]), texto=texto)


def gerar_codigo(
    sessao: Session,
    usuario: Usuario,
    agora: datetime,
    sortear: Callable[[], str] | None = None,
) -> Usuario:
    sessao.execute(
        update(Usuario)
        .where(Usuario.telegram_codigo_expira_em < agora)
        .values(telegram_codigo=None, telegram_codigo_expira_em=None)
    )
    for _ in range(TENTATIVAS_DE_SORTEIO):
        try:
            with sessao.begin_nested():
                usuario.telegram_codigo = (sortear or sortear_codigo)()
                usuario.telegram_codigo_expira_em = agora + VALIDADE_CODIGO
        except IntegrityError:
            continue
        return usuario
    raise RuntimeError("não deu para sortear um código livre; tente de novo")


def desvincular(sessao: Session, usuario: Usuario) -> None:
    usuario.telegram_chat_id = None
    usuario.telegram_codigo = None
    usuario.telegram_codigo_expira_em = None
    sessao.flush()


class LimiteDeTentativas:
    def __init__(
        self,
        maximo: int = MAX_TENTATIVAS_ERRADAS,
        janela: timedelta = JANELA_TENTATIVAS,
    ) -> None:
        self._maximo = maximo
        self._janela = janela
        self._erros: dict[int, list[datetime]] = {}

    def bloqueado(self, chat_id: int, agora: datetime) -> bool:
        recentes = [t for t in self._erros.get(chat_id, []) if agora - t < self._janela]
        if recentes:
            self._erros[chat_id] = recentes
        else:
            self._erros.pop(chat_id, None)
        return len(recentes) >= self._maximo

    def errou(self, chat_id: int, agora: datetime) -> None:
        self._erros.setdefault(chat_id, []).append(agora)

    def acertou(self, chat_id: int) -> None:
        self._erros.pop(chat_id, None)


def vincular(sessao: Session, codigo: str, chat_id: int, agora: datetime) -> str:
    usuario = sessao.scalar(select(Usuario).where(Usuario.telegram_codigo == codigo))
    if usuario is None:
        return RESPOSTA_INVALIDO
    if usuario.telegram_codigo_expira_em is None or usuario.telegram_codigo_expira_em <= agora:
        return RESPOSTA_EXPIRADO
    sessao.execute(
        update(Usuario)
        .where(Usuario.telegram_chat_id == chat_id, Usuario.id != usuario.id)
        .values(telegram_chat_id=None)
    )
    usuario.telegram_chat_id = chat_id
    usuario.telegram_codigo = None
    usuario.telegram_codigo_expira_em = None
    sessao.flush()
    return RESPOSTA_VINCULADO


class Vinculador:
    def __init__(
        self,
        cliente: ClienteDoBot,
        fabrica_sessao: Callable[[], Session],
        agora: Callable[[], datetime] = agora_utc,
        limite: LimiteDeTentativas | None = None,
    ) -> None:
        self._cliente = cliente
        self._fabrica_sessao = fabrica_sessao
        self._agora = agora
        self._limite = limite or LimiteDeTentativas()
        self.offset: int | None = None

    def rodar_uma_vez(self) -> int:
        try:
            updates = self._cliente.atualizacoes(self.offset)
        except Exception as exc:
            log.warning("não deu para ler as mensagens do bot: %s", exc)
            return 0
        respondidas = 0
        for update_ in updates:
            self.offset = int(update_["update_id"]) + 1
            mensagem = ler_mensagem(update_)
            if mensagem is None:
                continue
            resposta = self._responder(mensagem)
            if resposta is not None and self._enviar(mensagem.chat_id, resposta):
                respondidas += 1
        return respondidas

    def _responder(self, mensagem: Mensagem) -> str | None:
        agora = self._agora()
        codigo = codigo_da_mensagem(mensagem.texto)
        if codigo is None:
            return RESPOSTA_SEM_CODIGO
        if self._limite.bloqueado(mensagem.chat_id, agora):
            return RESPOSTA_MUITAS_TENTATIVAS
        if not _SEIS_DIGITOS.match(codigo):
            self._limite.errou(mensagem.chat_id, agora)
            return RESPOSTA_INVALIDO
        try:
            with self._fabrica_sessao() as sessao:
                resposta = vincular(sessao, codigo, mensagem.chat_id, agora)
                sessao.commit()
        except Exception:
            log.exception("erro ao vincular o Telegram (update %s)", mensagem.update_id)
            return None
        if resposta == RESPOSTA_VINCULADO:
            self._limite.acertou(mensagem.chat_id)
            log.info("Telegram vinculado (update %s)", mensagem.update_id)
        else:
            self._limite.errou(mensagem.chat_id, agora)
        return resposta

    def _enviar(self, chat_id: int, texto: str) -> bool:
        try:
            self._cliente.enviar(chat_id, texto)
        except Exception as exc:
            log.warning("não deu para responder no Telegram: %s", exc)
            return False
        return True
