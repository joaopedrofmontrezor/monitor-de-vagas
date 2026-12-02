import argparse
import logging
import sys
from collections.abc import Callable

from sqlalchemy.orm import Session

from app.config import settings
from app.db import SessionLocal
from app.services.resumo import EnviarEmail, enviador_padrao, rodar_resumo


def main(
    argv: list[str] | None = None,
    fabrica_sessao: Callable[[], Session] = SessionLocal,
    enviar: EnviarEmail | None = None,
) -> int:
    argparse.ArgumentParser(
        prog="python -m app.worker.resumo",
        description="Manda agora o e-mail de resumo das últimas 24 h (o worker manda todo dia).",
    ).parse_args(argv)
    enviar = enviar or enviador_padrao()
    if enviar is None:
        print("SMTP_HOST vazio: configure o .env (no Docker o compose já aponta para o Mailpit).")
        return 1
    resultado = rodar_resumo(fabrica_sessao, enviar)
    if resultado.erro:
        print(f"ERRO ({resultado.erro}): veja o log acima. Rodou o alembic upgrade head?")
        return 1
    print(
        f"resumo: {resultado.enviados} e-mails enviados ({resultado.vagas} vagas), "
        f"{resultado.falhas} falhas"
    )
    return 1 if resultado.falhas else 0


if __name__ == "__main__":
    logging.basicConfig(level=settings.log_level, format="%(asctime)s %(name)s %(message)s")
    sys.exit(main())
