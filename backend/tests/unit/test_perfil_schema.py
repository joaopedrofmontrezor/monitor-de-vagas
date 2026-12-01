import pytest
from pydantic import ValidationError

from app.schemas.perfil import MAX_PALAVRAS_CHAVE, PerfilEntrada


def test_padroes():
    perfil = PerfilEntrada()

    assert perfil.palavras_chave == []
    assert perfil.tipo == "estagio"
    assert perfil.aceita_remoto is True and perfil.ativo is True
    assert perfil.area is None and perfil.cidade is None


def test_limpa_e_tira_palavras_repetidas_sem_olhar_acento_nem_maiuscula():
    perfil = PerfilEntrada(
        palavras_chave=["  Python ", "dados", "python", "Dádos", "ciência  de dados"]
    )

    assert perfil.palavras_chave == ["Python", "dados", "ciência de dados"]


def test_aceita_o_maximo_de_palavras():
    palavras = [f"palavra{i}" for i in range(MAX_PALAVRAS_CHAVE)]

    assert PerfilEntrada(palavras_chave=palavras).palavras_chave == palavras


@pytest.mark.parametrize(
    "palavras",
    [
        [f"p{i}" for i in range(MAX_PALAVRAS_CHAVE + 1)],
        ["x" * 41],
        ["   "],
    ],
    ids=["11-palavras", "41-caracteres", "vazia"],
)
def test_recusa_palavras_fora_do_limite(palavras):
    with pytest.raises(ValidationError) as erro:
        PerfilEntrada(palavras_chave=palavras)

    assert erro.value.errors()[0]["loc"][0] == "palavras_chave"


def test_palavra_com_40_caracteres_passa():
    assert PerfilEntrada(palavras_chave=["x" * 40]).palavras_chave == ["x" * 40]


@pytest.mark.parametrize(
    ("digitada", "salva"),
    [("sp", "São Paulo - SP"), ("campinas", "Campinas - SP"), ("", None), ("a definir", None)],
)
def test_cidade_e_normalizada(digitada, salva):
    assert PerfilEntrada(cidade=digitada).cidade == salva


@pytest.mark.parametrize(("digitada", "salva"), [("  Dados  e BI ", "Dados e BI"), ("   ", None)])
def test_area_sem_espacos_sobrando(digitada, salva):
    assert PerfilEntrada(area=digitada).area == salva


@pytest.mark.parametrize("tipo", ["estagio", "junior", "edital"])
def test_aceita_os_tipos_de_vaga(tipo):
    assert PerfilEntrada(tipo=tipo).tipo == tipo


def test_recusa_tipo_desconhecido():
    with pytest.raises(ValidationError, match="tipo deve ser um de"):
        PerfilEntrada(tipo="clt")
