import pytest

from app.coletores.niveis import nivel_do_titulo, tipo_pelo_nivel


@pytest.mark.parametrize(
    ("titulo", "nivel"),
    [
        ("Estágio em Dados", "estagio"),
        ("Data Engineering Intern", "estagio"),
        ("Estagiária de RH", "estagio"),
        ("Desenvolvedor Júnior", "junior"),
        ("Dev Front-end Jr.", "junior"),
        ("Engenheira de Dados Pleno", "acima"),
        ("Senior Software Engineer", "acima"),
        ("Tech Lead Integrações", "acima"),
        ("Analista de Auditoria Interna", None),
        ("Desenvolvedor Front-end", None),
        (None, None),
    ],
)
def test_nivel_do_titulo(titulo, nivel):
    assert nivel_do_titulo(titulo) == nivel


def test_estagio_vence_quando_o_titulo_cita_mais_de_um_nivel():
    assert nivel_do_titulo("Estágio com mentoria de pessoas sênior") == "estagio"


@pytest.mark.parametrize(
    ("nivel", "incluir", "tipo"),
    [
        ("estagio", False, "estagio"),
        ("junior", False, None),
        ("junior", True, "junior"),
        ("acima", True, None),
        (None, True, None),
    ],
)
def test_tipo_pelo_nivel(nivel, incluir, tipo):
    assert tipo_pelo_nivel(nivel, incluir) == tipo
