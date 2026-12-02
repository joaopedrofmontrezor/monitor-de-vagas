import logging
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.config import settings
from app.models import AlertaEnviado, Perfil, Usuario, Vaga
from app.notificacoes.email import ClienteEmail, Email, formatar_resumo

log = logging.getLogger(__name__)

JANELA = timedelta(hours=24)

EnviarEmail = Callable[[Email], None]


@dataclass(frozen=True)
class ResultadoResumo:
    usuarios: int = 0
    enviados: int = 0
    falhas: int = 0
    vagas: int = 0
    erro: str | None = None


def agora_utc() -> datetime:
    return datetime.now(UTC)


def enviador_padrao() -> EnviarEmail | None:
    if not settings.smtp_host:
        log.info("sem SMTP_HOST: o resumo diário por e-mail fica desligado")
        return None
    return ClienteEmail(
        settings.smtp_host,
        settings.smtp_porta,
        settings.email_remetente,
        usuario=settings.smtp_usuario,
        senha=settings.smtp_senha,
        starttls=settings.smtp_starttls,
    ).enviar


def pendentes(sessao: Session, agora: datetime) -> dict[int, tuple[str, list[tuple[int, Vaga]]]]:
    consulta = (
        select(AlertaEnviado.id, Usuario.id, Usuario.email, Vaga)
        .join(Usuario, Usuario.id == AlertaEnviado.usuario_id)
        .join(Vaga, Vaga.id == AlertaEnviado.vaga_id)
        .join(Perfil, Perfil.usuario_id == Usuario.id)
        .where(
            AlertaEnviado.email_enviado_em.is_(None),
            AlertaEnviado.criado_em >= agora - JANELA,
            Perfil.ativo.is_(True),
        )
        .order_by(Usuario.id, AlertaEnviado.id)
    )
    por_usuario: dict[int, tuple[str, list[tuple[int, Vaga]]]] = {}
    for alerta_id, usuario_id, email, vaga in sessao.execute(consulta):
        por_usuario.setdefault(usuario_id, (email, []))[1].append((alerta_id, vaga))
    return por_usuario


def enviar_resumos(
    sessao: Session,
    enviar: EnviarEmail,
    agora: datetime | None = None,
    site_url: str | None = None,
) -> ResultadoResumo:
    agora = agora or agora_utc()
    site_url = site_url or settings.site_url
    grupos = pendentes(sessao, agora)
    enviados = falhas = vagas = 0
    for usuario_id, (email, itens) in grupos.items():
        mensagem = formatar_resumo(email, [vaga for _, vaga in itens], site_url)
        try:
            enviar(mensagem)
        except Exception as exc:
            falhas += 1
            log.warning("resumo do usuário %s não saiu: %s", usuario_id, exc)
            continue
        sessao.execute(
            update(AlertaEnviado)
            .where(AlertaEnviado.id.in_([alerta_id for alerta_id, _ in itens]))
            .values(email_enviado_em=agora)
        )
        sessao.commit()
        enviados += 1
        vagas += len(itens)

    resultado = ResultadoResumo(len(grupos), enviados, falhas, vagas)
    log.info(
        "resumo diário: %d usuários com vaga nova, %d e-mails enviados (%d vagas), %d falhas",
        resultado.usuarios,
        resultado.enviados,
        resultado.vagas,
        resultado.falhas,
    )
    return resultado


def rodar_resumo(
    fabrica_sessao: Callable[[], Session], enviar: EnviarEmail | None
) -> ResultadoResumo:
    if enviar is None:
        return ResultadoResumo()
    try:
        with fabrica_sessao() as sessao:
            return enviar_resumos(sessao, enviar)
    except Exception as exc:
        log.exception("não deu para montar o resumo diário")
        return ResultadoResumo(erro=type(exc).__name__)
