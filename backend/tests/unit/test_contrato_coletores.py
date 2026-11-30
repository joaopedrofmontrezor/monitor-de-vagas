import json
import re
from collections.abc import Callable
from pathlib import Path
from urllib.parse import parse_qsl, urlsplit

import httpx
import pytest

from app.coletores.base import TIPOS_VAGA, ColetaParcial, Coletor, VagaColetada
from app.coletores.github import ColetorGitHub
from app.coletores.greenhouse import ColetorGreenhouse
from app.coletores.http import ClienteHttp
from app.coletores.registry import INTERVALO_MINIMO_HORAS, registro_padrao

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"
COLETORES = registro_padrao().nomes()


def chave(url: str) -> tuple[str, str, tuple]:
    partes = urlsplit(url)
    return partes.netloc, partes.path, tuple(sorted(parse_qsl(partes.query)))


def cliente_de_fixture(nome: str) -> Callable[[], ClienteHttp]:
    pasta = FIXTURES / nome
    rotas = json.loads((pasta / "rotas.json").read_text(encoding="utf-8"))
    respostas = {chave(url): pasta / arquivo for url, arquivo in rotas.items()}

    def servidor(request: httpx.Request) -> httpx.Response:
        arquivo = respostas.get(chave(str(request.url)))
        if arquivo is None:
            return httpx.Response(404, json={"erro": f"sem fixture para {request.url}"})
        return httpx.Response(200, content=arquivo.read_bytes())

    return lambda: ClienteHttp(transport=httpx.MockTransport(servidor), dormir=lambda _: None)


FABRICAS: dict[str, Callable[[], Coletor]] = {
    "greenhouse": lambda: ColetorGreenhouse(
        {"btgpactual": "BTG Pactual"}, criar_cliente=cliente_de_fixture("greenhouse")
    ),
    "github": lambda: ColetorGitHub(criar_cliente=cliente_de_fixture("github")),
}


def coletor_de_contrato(nome: str) -> Coletor:
    if nome not in FABRICAS:
        pytest.fail(
            f"O coletor {nome!r} está no registro_padrao() mas não tem fixture de contrato. "
            f"Salve as respostas da fonte em backend/tests/fixtures/{nome}/ com um rotas.json "
            f"(URL -> arquivo) e acrescente {nome!r} em FABRICAS, em {Path(__file__).name}.",
            pytrace=False,
        )
    return FABRICAS[nome]()


@pytest.mark.parametrize("nome", COLETORES)
def test_coletor_tem_nome_e_intervalo_validos(nome):
    coletor = registro_padrao().obter(nome)

    assert coletor.nome == nome
    assert re.fullmatch(r"[a-z][a-z0-9_]*", coletor.nome)
    assert isinstance(coletor.intervalo_horas, int)
    assert coletor.intervalo_horas >= INTERVALO_MINIMO_HORAS


@pytest.mark.parametrize("nome", COLETORES)
def test_coletor_devolve_vagas_validas_com_a_fixture(nome):
    registrado = registro_padrao().obter(nome)
    coletor = coletor_de_contrato(nome)
    assert type(coletor) is type(registrado), "a fábrica de contrato monta outra classe"

    try:
        vagas = coletor.coletar()
    except ColetaParcial as parcial:
        pytest.fail(f"{nome}: a fixture está incompleta ({'; '.join(parcial.erros)})")

    assert isinstance(vagas, list)
    assert vagas, f"{nome}: a fixture precisa ter ao menos uma vaga que passe nos filtros"
    for vaga in vagas:
        assert isinstance(vaga, VagaColetada)
        assert vaga.url.startswith(("https://", "http://"))
        assert vaga.titulo.strip()
        assert vaga.fonte == nome
        assert vaga.tipo in TIPOS_VAGA


def test_coletor_sem_fixture_falha_com_mensagem_clara():
    with pytest.raises(pytest.fail.Exception) as erro:
        coletor_de_contrato("lever")

    mensagem = str(erro.value)
    assert "'lever'" in mensagem
    assert "backend/tests/fixtures/lever/" in mensagem
    assert "FABRICAS" in mensagem


def test_todo_coletor_com_fabrica_esta_registrado():
    assert set(FABRICAS) == set(COLETORES)
