import pytest
from fastapi.testclient import TestClient

from app.config import Settings, com_driver_psycopg, settings
from app.main import app
from app.services.auth import SegredoInseguro


@pytest.mark.parametrize(
    ("original", "esperada"),
    [
        ("postgres://u:s@host:5432/banco", "postgresql+psycopg://u:s@host:5432/banco"),
        (
            "postgresql://u:s@host/banco?sslmode=require",
            "postgresql+psycopg://u:s@host/banco?sslmode=require",
        ),
        ("postgresql+psycopg://u:s@host/banco", "postgresql+psycopg://u:s@host/banco"),
        ("sqlite:///arquivo.db", "sqlite:///arquivo.db"),
    ],
)
def test_url_do_banco_sempre_usa_o_psycopg(original, esperada):
    assert com_driver_psycopg(original) == esperada


def test_settings_aceita_url_com_esquema_postgres():
    config = Settings(_env_file=None, database_url="postgres://u:s@dpg-abc/monitor")

    assert config.database_url == "postgresql+psycopg://u:s@dpg-abc/monitor"


def test_api_nao_sobe_fora_do_local_sem_jwt_segredo(monkeypatch):
    monkeypatch.setattr(settings, "ambiente", "producao")
    monkeypatch.setattr(settings, "jwt_segredo", "")

    with pytest.raises(SegredoInseguro), TestClient(app):
        pass


def test_api_sobe_fora_do_local_com_jwt_segredo(monkeypatch):
    monkeypatch.setattr(settings, "ambiente", "producao")
    monkeypatch.setattr(settings, "jwt_segredo", "x" * 40)

    with TestClient(app) as cliente:
        assert cliente.get("/docs").status_code == 200
