import pytest
from sqlalchemy import func, select

from app.models import Perfil

pytestmark = pytest.mark.integracao

PERFIL = {
    "area": "Dados",
    "palavras_chave": ["python", "dados"],
    "cidade": "sp",
    "aceita_remoto": True,
    "tipo": "estagio",
    "ativo": True,
}


def test_sem_login_retorna_401(client):
    assert client.get("/perfil").status_code == 401
    assert client.put("/perfil", json=PERFIL).status_code == 401


def test_perfil_novo_vem_com_os_padroes(api_logada, criar_usuario):
    resp = api_logada(criar_usuario()).get("/perfil")

    assert resp.status_code == 200
    assert resp.json() == {
        "area": None,
        "palavras_chave": [],
        "cidade": None,
        "aceita_remoto": True,
        "tipo": "estagio",
        "ativo": True,
        "configurado": False,
        "atualizado_em": None,
    }


def test_salvar_cria_e_depois_atualiza_o_mesmo_perfil(api_logada, criar_usuario, sessao):
    api = api_logada(criar_usuario())

    criado = api.put("/perfil", json=PERFIL)
    atualizado = api.put("/perfil", json=PERFIL | {"palavras_chave": ["react"], "ativo": False})

    assert criado.status_code == 200
    assert criado.json()["cidade"] == "São Paulo - SP"
    assert criado.json()["configurado"] is True
    assert atualizado.json()["palavras_chave"] == ["react"]
    assert atualizado.json()["ativo"] is False
    assert sessao.scalar(select(func.count()).select_from(Perfil)) == 1
    assert api.get("/perfil").json() == atualizado.json()


def test_usuario_so_le_e_altera_o_proprio_perfil(api_logada, criar_usuario):
    ana = criar_usuario("ana@exemplo.com")
    bia = criar_usuario("bia@exemplo.com")
    api_logada(ana).put("/perfil", json=PERFIL)

    api = api_logada(bia)
    assert api.get("/perfil").json()["configurado"] is False
    api.put("/perfil", json=PERFIL | {"palavras_chave": ["design"]})

    assert api_logada(ana).get("/perfil").json()["palavras_chave"] == ["python", "dados"]
    assert api_logada(bia).get("/perfil").json()["palavras_chave"] == ["design"]


@pytest.mark.parametrize(
    "mudanca",
    [
        {"palavras_chave": [f"p{i}" for i in range(11)]},
        {"palavras_chave": ["x" * 41]},
        {"tipo": "clt"},
    ],
    ids=["11-palavras", "palavra-longa", "tipo"],
)
def test_dados_invalidos_retornam_422_e_nao_gravam(api_logada, criar_usuario, sessao, mudanca):
    resp = api_logada(criar_usuario()).put("/perfil", json=PERFIL | mudanca)

    assert resp.status_code == 422
    assert sessao.scalar(select(func.count()).select_from(Perfil)) == 0


def test_apagar_usuario_apaga_o_perfil(api_logada, criar_usuario, sessao):
    ana = criar_usuario()
    api_logada(ana).put("/perfil", json=PERFIL)

    sessao.delete(ana)
    sessao.flush()
    sessao.expire_all()

    assert sessao.scalar(select(func.count()).select_from(Perfil)) == 0
