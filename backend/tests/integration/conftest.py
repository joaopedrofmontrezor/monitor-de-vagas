from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy.orm import Session

from app.api.deps import COOKIE_SESSAO
from app.models import Usuario
from app.services.auth import criar_token

PASTA_BACKEND = Path(__file__).resolve().parents[2]


def criar_config_alembic(conexao) -> Config:
    config = Config(str(PASTA_BACKEND / "alembic.ini"))
    config.set_main_option("script_location", str(PASTA_BACKEND / "alembic"))
    config.attributes["conexao"] = conexao
    config.attributes["configurar_logs"] = False
    return config


@pytest.fixture(scope="session")
def banco_migrado(banco_disponivel, engine_teste):
    with engine_teste.begin() as conexao:
        command.upgrade(criar_config_alembic(conexao), "head")


@pytest.fixture
def sessao(banco_migrado, engine_teste):
    with engine_teste.connect() as conexao:
        transacao = conexao.begin()
        sessao = Session(bind=conexao, join_transaction_mode="create_savepoint")
        try:
            yield sessao
        finally:
            sessao.close()
            transacao.rollback()


@pytest.fixture
def config_alembic():
    return criar_config_alembic


@pytest.fixture
def criar_usuario(sessao):
    def _criar(email: str = "ana@exemplo.com", **campos) -> Usuario:
        usuario = Usuario(email=email, senha_hash="hash-de-teste", **campos)
        sessao.add(usuario)
        sessao.flush()
        return usuario

    return _criar


@pytest.fixture
def api_logada(client, sessao, sobrescrever_db):
    sobrescrever_db(sessao)

    def _entrar_como(usuario):
        client.cookies.set(COOKIE_SESSAO, criar_token(usuario.id))
        return client

    return _entrar_como
