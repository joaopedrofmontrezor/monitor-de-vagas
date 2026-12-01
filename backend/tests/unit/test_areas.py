import pytest

from app.services.areas import AREAS, OUTRAS, area_da_vaga


@pytest.mark.parametrize(
    ("titulo", "area"),
    [
        ("Estágio em Engenharia de Dados", "Dados"),
        ("Data Engineering Intern", "Dados"),
        ("Estágio em BI", "Dados"),
        ("Estágio em Desenvolvimento Back-end (Python)", "Desenvolvimento"),
        ("Desenvolvedora Front-end Júnior", "Desenvolvimento"),
        ("Estagiário(a) de Threat Intelligence", "Desenvolvimento"),
        ("Estágio em UX Design", "Produto e design"),
        ("Estágio em Marketing", "Negócios"),
        ("Estágio | Suporte à Diretoria e Operacional", "Negócios"),
        ("Estágio em Biologia", OUTRAS),
        ("Estágio de Férias UNICAMP", OUTRAS),
    ],
)
def test_area_da_vaga(titulo, area):
    assert area_da_vaga(titulo) == area


def test_primeira_area_que_casa_vence():
    assert area_da_vaga("Estágio em Dados de Marketing") == "Dados"


def test_outras_nao_e_uma_area_da_tabela():
    assert OUTRAS not in AREAS
