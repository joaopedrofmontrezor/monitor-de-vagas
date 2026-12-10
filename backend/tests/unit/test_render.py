from pathlib import Path

import pytest
import yaml

from app.config import Settings

RAIZ = Path(__file__).resolve().parents[3]
BLUEPRINT = RAIZ / "render.yaml"

pytestmark = pytest.mark.skipif(
    not BLUEPRINT.exists(), reason="render.yaml fica fora de backend/ (no Docker só há backend/)"
)


@pytest.fixture(scope="module")
def servicos() -> dict[str, dict]:
    dados = yaml.safe_load(BLUEPRINT.read_text(encoding="utf-8"))
    return {s["name"]: s for s in dados["services"]}


def variaveis(servico: dict) -> dict[str, dict]:
    return {v["key"]: v for v in servico.get("envVars", [])}


def test_toda_variavel_do_blueprint_existe_no_settings(servicos):
    campos = set(Settings.model_fields)
    for nome, servico in servicos.items():
        desconhecidas = {k for k in variaveis(servico) if k.lower() not in campos}
        assert not desconhecidas, (nome, desconhecidas)


def test_api_tem_o_que_precisa_em_producao(servicos):
    api = variaveis(servicos["monitor-vagas-api"])

    assert api["AMBIENTE"]["value"] == "producao"
    assert "fromDatabase" in api["DATABASE_URL"]
    assert api["JWT_SEGREDO"].get("generateValue") is True
    assert api["TELEGRAM_BOT_TOKEN"].get("sync") is False
    assert api["TELEGRAM_BOT_USUARIO"].get("sync") is False


def test_worker_tem_banco_telegram_e_smtp(servicos):
    worker = variaveis(servicos["monitor-vagas-worker"])

    assert "fromDatabase" in worker["DATABASE_URL"]
    for chave in ("TELEGRAM_BOT_TOKEN", "SMTP_HOST", "SMTP_USUARIO", "SMTP_SENHA", "SITE_URL"):
        assert worker[chave].get("sync") is False, chave
    assert worker["SMTP_STARTTLS"]["value"] == "true"


def test_segredos_nunca_tem_valor_no_git(servicos):
    segredos = {"JWT_SEGREDO", "TELEGRAM_BOT_TOKEN", "SMTP_SENHA", "SMTP_USUARIO"}
    for nome, servico in servicos.items():
        for chave, variavel in variaveis(servico).items():
            if chave in segredos:
                assert "value" not in variavel, (nome, chave)


def test_so_a_api_aplica_migrations(servicos):
    api = servicos["monitor-vagas-api"]["dockerCommand"]
    worker = servicos["monitor-vagas-worker"]["dockerCommand"]

    assert api.index("alembic upgrade head") < api.index("uvicorn")
    assert "alembic" not in worker


def test_servicos_usam_o_dockerfile_do_backend(servicos):
    for servico in servicos.values():
        assert (RAIZ / servico["dockerfilePath"]).is_file()
        assert servico["dockerContext"] == "./backend"
