from dataclasses import dataclass, field

import pytest

from app.services.matching import local_combina, tem_palavra_chave, vaga_combina


@dataclass
class VagaTeste:
    titulo: str = "Estágio em Desenvolvimento"
    descricao: str = ""
    tipo: str = "estagio"
    cidade: str | None = "São Paulo - SP"
    remoto: bool = False


@dataclass
class PerfilTeste:
    palavras_chave: list[str] = field(default_factory=lambda: ["python"])
    tipo: str = "estagio"
    cidade: str | None = "São Paulo - SP"
    aceita_remoto: bool = True


CASOS = [
    ("titulo-com-palavra", VagaTeste(titulo="Estágio Python"), PerfilTeste(), True),
    ("descricao-com-palavra", VagaTeste(descricao="Usamos Python e SQL"), PerfilTeste(), True),
    (
        "java-nao-casa-javascript",
        VagaTeste(titulo="Estágio JavaScript"),
        PerfilTeste(palavras_chave=["java"]),
        False,
    ),
    (
        "javascript-casa-javascript",
        VagaTeste(titulo="Estágio JavaScript"),
        PerfilTeste(palavras_chave=["javascript"]),
        True,
    ),
    (
        "sem-acento-e-maiuscula",
        VagaTeste(titulo="Estágio em CIÊNCIA DE DADOS"),
        PerfilTeste(palavras_chave=["ciencia de dados"]),
        True,
    ),
    (
        "palavra-com-simbolo",
        VagaTeste(descricao="Stack: C#, .NET e Node.js"),
        PerfilTeste(palavras_chave=["node.js"]),
        True,
    ),
    (
        "limite-conhecido-c-casa-em-c#",
        VagaTeste(descricao="Stack: C#"),
        PerfilTeste(palavras_chave=["c"]),
        True,
    ),
    ("sem-palavra-nenhuma", VagaTeste(), PerfilTeste(palavras_chave=[]), False),
    ("palavra-ausente", VagaTeste(titulo="Estágio em RH"), PerfilTeste(), False),
    ("tipo-diferente", VagaTeste(titulo="Python Júnior", tipo="junior"), PerfilTeste(), False),
    (
        "outra-cidade",
        VagaTeste(titulo="Estágio Python", cidade="Curitiba - PR"),
        PerfilTeste(),
        False,
    ),
    (
        "cidade-escrita-diferente",
        VagaTeste(titulo="Estágio Python", cidade="sao paulo - sp"),
        PerfilTeste(),
        True,
    ),
    (
        "remota-e-perfil-aceita",
        VagaTeste(titulo="Estágio Python", cidade="Recife - PE", remoto=True),
        PerfilTeste(),
        True,
    ),
    (
        "remota-e-perfil-nao-aceita",
        VagaTeste(titulo="Estágio Python", cidade="Recife - PE", remoto=True),
        PerfilTeste(aceita_remoto=False),
        False,
    ),
    (
        "perfil-sem-cidade-aceita-presencial",
        VagaTeste(titulo="Estágio Python", cidade="Recife - PE"),
        PerfilTeste(cidade=None),
        True,
    ),
    (
        "perfil-sem-cidade-e-sem-remoto",
        VagaTeste(titulo="Estágio Python", remoto=True),
        PerfilTeste(cidade=None, aceita_remoto=False),
        False,
    ),
    (
        "vaga-sem-cidade-perfil-com-cidade",
        VagaTeste(titulo="Estágio Python", cidade=None),
        PerfilTeste(),
        False,
    ),
    (
        "basta-uma-palavra",
        VagaTeste(titulo="Estágio em Dados"),
        PerfilTeste(palavras_chave=["react", "dados"]),
        True,
    ),
]


@pytest.mark.parametrize(
    ("vaga", "perfil", "esperado"), [c[1:] for c in CASOS], ids=[c[0] for c in CASOS]
)
def test_vaga_combina(vaga, perfil, esperado):
    assert vaga_combina(vaga, perfil) is esperado


def test_descricao_vazia_ou_none_nao_quebra():
    vaga = VagaTeste(titulo="Estágio Python")
    vaga.descricao = None

    assert vaga_combina(vaga, PerfilTeste())


@pytest.mark.parametrize(
    ("texto", "palavras", "esperado"),
    [
        ("Desenvolvedor React", ["react"], True),
        ("Desenvolvedor React Native", ["react native"], True),
        ("Reactor nuclear", ["react"], False),
        ("Estágio", ["  "], False),
        ("Estágio em BI", ["bi"], True),
        ("Estágio em Biologia", ["bi"], False),
    ],
)
def test_tem_palavra_chave_por_palavra_inteira(texto, palavras, esperado):
    assert tem_palavra_chave(texto, palavras) is esperado


def test_local_combina_aceita_remoto_mesmo_com_cidade_diferente():
    assert local_combina(VagaTeste(cidade="Recife - PE", remoto=True), PerfilTeste())
