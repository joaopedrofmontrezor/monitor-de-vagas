import logging
import signal
from collections.abc import Callable
from datetime import UTC, datetime, timedelta

from apscheduler.schedulers.base import BaseScheduler
from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger

from app.coletores.base import Coletor
from app.coletores.registry import INTERVALO_MINIMO_HORAS, RegistroColetores, registro_padrao
from app.config import settings
from app.db import SessionLocal
from app.notificacoes.telegram import ClienteTelegram
from app.services.alertas import alertar, enviador_padrao
from app.services.pipeline import agora_utc, executar_todos, ultima_execucao
from app.services.resumo import enviador_padrao as enviador_de_email
from app.services.resumo import rodar_resumo
from app.services.vinculo_telegram import Vinculador

log = logging.getLogger("worker")

TOLERANCIA_ATRASO_S = 3600
FUSO_DO_RESUMO = "America/Sao_Paulo"


def intervalo_efetivo(coletor: Coletor, sobrescrito: int | None) -> int:
    if sobrescrito is None:
        return coletor.intervalo_horas
    if sobrescrito < INTERVALO_MINIMO_HORAS:
        raise ValueError(
            f"COLETA_INTERVALO_HORAS={sobrescrito}; o mínimo é {INTERVALO_MINIMO_HORAS}h (ADR-0003)"
        )
    return sobrescrito


def proxima_execucao(ultima: datetime | None, intervalo_horas: int, agora: datetime) -> datetime:
    if ultima is None:
        return agora
    return max(agora, ultima + timedelta(hours=intervalo_horas))


def agendar(
    scheduler: BaseScheduler,
    registro: RegistroColetores,
    *,
    executar: Callable[[Coletor], object],
    ultima: Callable[[str], datetime | None],
    intervalo_sobrescrito: int | None = None,
    agora: Callable[[], datetime] = agora_utc,
) -> None:
    for coletor in registro.todos():
        horas = intervalo_efetivo(coletor, intervalo_sobrescrito)
        quando = proxima_execucao(ultima(coletor.nome), horas, agora())
        scheduler.add_job(
            executar,
            IntervalTrigger(hours=horas, timezone=UTC),
            args=[coletor],
            id=coletor.nome,
            name=f"coleta {coletor.nome}",
            next_run_time=quando,
            max_instances=1,
            coalesce=True,
            misfire_grace_time=TOLERANCIA_ATRASO_S,
        )
        log.info("%s: a cada %dh, próxima em %s", coletor.nome, horas, quando.isoformat())


def agendar_telegram(scheduler: BaseScheduler, rodar: Callable[[], object], segundos: int) -> None:
    scheduler.add_job(
        rodar,
        IntervalTrigger(seconds=max(segundos, 1), timezone=UTC),
        id="telegram",
        name="vínculo do telegram",
        max_instances=1,
        coalesce=True,
    )
    log.info("telegram: lendo as mensagens do bot a cada %ds", max(segundos, 1))


def agendar_resumo(scheduler: BaseScheduler, rodar: Callable[[], object], hora: int) -> None:
    if not 0 <= hora <= 23:
        raise ValueError(f"RESUMO_HORA={hora}; use uma hora de 0 a 23")
    scheduler.add_job(
        rodar,
        CronTrigger(hour=hora, minute=0, timezone=FUSO_DO_RESUMO),
        id="resumo-email",
        name="resumo diário por e-mail",
        max_instances=1,
        coalesce=True,
        misfire_grace_time=TOLERANCIA_ATRASO_S,
    )
    log.info("resumo por e-mail: todo dia às %02dh (horário de Brasília)", hora)


def _executar(coletor: Coletor) -> None:
    resultados = executar_todos([coletor], SessionLocal)
    alertar(resultados, SessionLocal, enviador_padrao())


def _ultima(nome: str) -> datetime | None:
    try:
        with SessionLocal() as sessao:
            return ultima_execucao(sessao, nome)
    except Exception:
        log.warning("não deu para ler a última coleta de %s; rodou o make migrate?", nome)
        return None


def main() -> None:
    logging.basicConfig(level=settings.log_level, format="%(asctime)s %(name)s %(message)s")
    registro = registro_padrao()
    scheduler = BlockingScheduler(timezone=UTC)
    agendar(
        scheduler,
        registro,
        executar=_executar,
        ultima=_ultima,
        intervalo_sobrescrito=settings.coleta_intervalo_horas,
    )
    if settings.telegram_bot_token:
        vinculador = Vinculador(ClienteTelegram(settings.telegram_bot_token), SessionLocal)
        agendar_telegram(scheduler, vinculador.rodar_uma_vez, settings.telegram_intervalo_segundos)
    else:
        log.info("sem TELEGRAM_BOT_TOKEN: o vínculo pelo /start fica desligado")
    enviar_email = enviador_de_email()
    if enviar_email is not None:
        agendar_resumo(
            scheduler, lambda: rodar_resumo(SessionLocal, enviar_email), settings.resumo_hora
        )
    if not len(registro):
        log.warning("nenhum coletor registrado; o worker fica no ar sem jobs")

    def parar(*_: object) -> None:
        log.info("parando o worker")
        scheduler.shutdown(wait=False)

    signal.signal(signal.SIGTERM, parar)
    signal.signal(signal.SIGINT, parar)

    log.info("worker no ar (ambiente=%s, %d coletores)", settings.ambiente, len(registro))
    scheduler.start()
    log.info("worker encerrado")


if __name__ == "__main__":
    main()
