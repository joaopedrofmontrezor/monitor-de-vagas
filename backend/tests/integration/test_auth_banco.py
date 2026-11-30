import logging

import pytest
from sqlalchemy import select

from app.models import Usuario

pytestmark = pytest.mark.integracao

SENHA = "senha-forte-123"


@pytest.fixture
def api(client, sessao, sobrescrever_db):
    sobrescrever_db(sessao)
    return client


def cadastrar(api, email="ana@exemplo.com", senha=SENHA):
    return api.post("/auth/cadastro", json={"email": email, "senha": senha})


def entrar(api, email="ana@exemplo.com", senha=SENHA):
    return api.post("/auth/login", json={"email": email, "senha": senha})


def test_cadastro_cria_usuario_com_hash(api, sessao):
    resp = cadastrar(api, email="  Ana@Exemplo.com ")

    assert resp.status_code == 201
    corpo = resp.json()
    assert corpo["email"] == "ana@exemplo.com"
    assert corpo["telegram_vinculado"] is False
    assert set(corpo) == {"id", "email", "telegram_vinculado", "criado_em"}
    usuario = sessao.scalar(select(Usuario))
    assert usuario.senha_hash.startswith("$argon2id$")
    assert "set-cookie" not in resp.headers


def test_email_repetido_retorna_409_mesmo_com_maiusculas(api):
    cadastrar(api)

    resp = cadastrar(api, email="ANA@exemplo.com")

    assert resp.status_code == 409
    assert resp.json() == {"detail": "E-mail já cadastrado"}


@pytest.mark.parametrize(
    ("email", "senha", "campo"),
    [("ana@exemplo.com", "curta", "senha"), ("nao-e-email", SENHA, "email")],
)
def test_dados_invalidos_retornam_422_sem_ecoar_a_senha(api, email, senha, campo):
    resp = cadastrar(api, email=email, senha=senha)

    assert resp.status_code == 422
    assert resp.json()["detail"][0]["loc"] == ["body", campo]
    assert senha not in resp.text


def test_login_devolve_cookie_httponly(api):
    cadastrar(api)

    resp = entrar(api, email="ANA@exemplo.com")

    assert resp.status_code == 200
    assert resp.json()["email"] == "ana@exemplo.com"
    cookie = resp.headers["set-cookie"]
    assert cookie.startswith("sessao=")
    assert "HttpOnly" in cookie
    assert "SameSite=lax" in cookie
    assert "Max-Age=86400" in cookie


@pytest.mark.parametrize(
    ("email", "senha"),
    [("ana@exemplo.com", "senha-errada-1"), ("bia@exemplo.com", SENHA)],
    ids=["senha-errada", "email-inexistente"],
)
def test_login_errado_retorna_401_com_a_mesma_mensagem(api, email, senha):
    cadastrar(api)

    resp = entrar(api, email=email, senha=senha)

    assert resp.status_code == 401
    assert resp.json() == {"detail": "E-mail ou senha incorretos"}
    assert "set-cookie" not in resp.headers


def test_rota_protegida_sem_cookie_retorna_401(api):
    resp = api.get("/auth/eu")

    assert resp.status_code == 401
    assert resp.json() == {"detail": "Faça login para continuar"}


def test_rota_protegida_com_cookie_invalido_retorna_401(api):
    api.cookies.set("sessao", "token-inventado")

    assert api.get("/auth/eu").status_code == 401


def test_fluxo_cadastro_login_eu_logout(api):
    cadastrar(api)
    entrar(api)

    eu = api.get("/auth/eu")
    assert eu.status_code == 200
    assert eu.json()["email"] == "ana@exemplo.com"

    sair = api.post("/auth/logout")
    assert sair.status_code == 204
    assert 'sessao=""' in sair.headers["set-cookie"]
    assert api.get("/auth/eu").status_code == 401


def test_usuario_apagado_perde_a_sessao(api, sessao):
    cadastrar(api)
    entrar(api)
    sessao.delete(sessao.scalar(select(Usuario)))
    sessao.flush()

    assert api.get("/auth/eu").status_code == 401


def test_senha_nunca_aparece_em_resposta_nem_em_log(api, caplog):
    caplog.set_level(logging.DEBUG)

    respostas = [cadastrar(api), cadastrar(api), entrar(api), entrar(api, senha="errada-123")]

    for resp in respostas:
        assert SENHA not in resp.text
        assert "errada-123" not in resp.text
        assert "senha_hash" not in resp.text
    assert SENHA not in caplog.text
    assert "errada-123" not in caplog.text
