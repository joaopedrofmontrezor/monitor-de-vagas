import logging
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.config import settings
from app.models import AlertaEnviado, Vaga
from app.notificacoes.telegram import ClienteTelegram, formatar_vaga
from app.repositories.perfis import PerfilRepository
from app.services.matching import vaga_combina
from app.services.pipeline import ResultadoColeta

log = logging.getLogger(__name__)

Enviar = Callable[[int, str], None]


@dataclass(frozen=True)
class ResumoAlertas:
    vagas: int = 0
    perfis: int = 0
    alertas_novos: int = 0
    enviados_telegram: int = 0
    falhas_telegram: int = 0


def agora_utc() -> datetime:
    return datetime.now(UTC)


def enviador_padrao() -> Enviar | None:
    if not settings.telegram_bot_token:
        log.info("sem TELEGRAM_BOT_TOKEN: os alertas são só gravados em alertas_enviados")
        return None
    return ClienteTelegram(settings.telegram_bot_token).enviar


def registrar_alertas(
    sessao: Session,
    ids_vagas: Sequence[int],
    enviar: Enviar | None = None,
    agora: Callable[[], datetime] = agora_utc,
) -> ResumoAlertas:
    if not ids_vagas:
        return ResumoAlertas()
    vagas = list(sessao.scalars(select(Vaga).where(Vaga.id.in_(ids_vagas)).order_by(Vaga.id)))
    perfis = PerfilRepository(sessao).ativos()
    novos = enviados = falhas = 0

    for perfil, usuario in perfis:
        for vaga in vagas:
            if not vaga_combina(vaga, perfil) or not _gravar(sessao, usuario.id, vaga.id):
                continue
            sessao.commit()
            novos += 1
            if enviar is not None and usuario.telegram_chat_id is not None:
                if _enviar(enviar, usuario.telegram_chat_id, vaga):
                    enviados += 1
                    _marcar_enviado(sessao, usuario.id, vaga.id, agora())
                    sessao.commit()
                else:
                    falhas += 1

    resumo = ResumoAlertas(len(vagas), len(perfis), novos, enviados, falhas)
    log.info(
        "alertas: %d vagas novas x %d perfis = %d alertas (%d no Telegram, %d falhas)",
        resumo.vagas,
        resumo.perfis,
        resumo.alertas_novos,
        resumo.enviados_telegram,
        resumo.falhas_telegram,
    )
    return resumo


def alertar(
    resultados: Iterable[ResultadoColeta],
    fabrica_sessao: Callable[[], Session],
    enviar: Enviar | None = None,
) -> ResumoAlertas:
    ids = [i for resultado in resultados for i in resultado.ids_novos]
    if not ids:
        return ResumoAlertas()
    try:
        with fabrica_sessao() as sessao:
            return registrar_alertas(sessao, ids, enviar)
    except Exception:
        log.exception("não deu para gerar os alertas de %d vagas novas", len(ids))
        return ResumoAlertas(vagas=len(ids))


def _enviar(enviar: Enviar, chat_id: int, vaga: Vaga) -> bool:
    try:
        enviar(chat_id, formatar_vaga(vaga))
    except Exception as exc:
        log.warning("alerta da vaga %s não foi para o Telegram: %s", vaga.id, exc)
        return False
    return True


def _gravar(sessao: Session, usuario_id: int, vaga_id: int) -> bool:
    comando = (
        insert(AlertaEnviado)
        .values(usuario_id=usuario_id, vaga_id=vaga_id)
        .on_conflict_do_nothing()
        .returning(AlertaEnviado.id)
    )
    return sessao.scalar(comando) is not None


def _marcar_enviado(sessao: Session, usuario_id: int, vaga_id: int, quando: datetime) -> None:
    alerta = sessao.scalar(
        select(AlertaEnviado).where(
            AlertaEnviado.usuario_id == usuario_id, AlertaEnviado.vaga_id == vaga_id
        )
    )
    if alerta is not None:
        alerta.telegram_enviado_em = quando
