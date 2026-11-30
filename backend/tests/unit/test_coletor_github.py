import json
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import parse_qsl, urlsplit

import httpx
import pytest

from app.coletores.base import ColetaParcial
from app.coletores.github import (
    REPOSITORIOS_PADRAO,
    ColetorGitHub,
    Repositorio,
    separar_titulo,
    tipo_da_issue,
)
from app.coletores.http import USER_AGENT, ClienteHttp

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "github"
ROTAS = json.loads((FIXTURES / "rotas.json").read_text(encoding="utf-8"))
FRONTENDBR = REPOSITORIOS_PADRAO[0]


def chave(url: str | httpx.URL) -> tuple[str, tuple]:
    partes = urlsplit(str(url))
    return partes.path, tuple(sorted(parse_qsl(partes.query)))


RESPOSTAS = {chave(url): arquivo for url, arquivo in ROTAS.items()}


class ApiFalsa:
    def __init__(self, falhar: dict[str, int] | None = None) -> None:
        self.recebidas: list[httpx.Request] = []
        self.falhar = falhar or {}

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.recebidas.append(request)
        label = request.url.params.get("labels", "")
        if label in self.falhar:
            return httpx.Response(self.falhar[label], json={"message": "API rate limit exceeded"})
        arquivo = RESPOSTAS.get(chave(request.url))
        if arquivo is None:
            return httpx.Response(404, json={"message": "Not Found"})
        return httpx.Response(200, content=(FIXTURES / arquivo).read_bytes())


def coletor(api: ApiFalsa, **opcoes) -> ColetorGitHub:
    def criar_cliente() -> ClienteHttp:
        return ClienteHttp(transport=httpx.MockTransport(api), dormir=lambda _: None)

    return ColetorGitHub(criar_cliente=criar_cliente, **opcoes)


def por_url(vagas):
    return {v.url.rsplit("/", 2)[-2] + "/" + v.url.rsplit("/", 1)[1]: v for v in vagas}


def test_coleta_estagio_e_junior_dos_dois_repositorios():
    api = ApiFalsa()

    vagas = por_url(coletor(api).coletar())

    assert sorted(vagas) == [
        "issues/14099",
        "issues/14102",
        "issues/14105",
        "issues/8598",
        "issues/8601",
        "issues/8603",
    ]
    assert {v.tipo for v in vagas.values()} == {"estagio", "junior"}
    assert all(v.fonte == "github" for v in vagas.values())
    assert len(api.recebidas) == 4
    assert all(r.headers["user-agent"] == USER_AGENT for r in api.recebidas)
    assert all(r.url.params["state"] == "open" for r in api.recebidas)


def test_monta_a_vaga_a_partir_da_issue():
    vaga = next(v for v in coletor(ApiFalsa()).coletar() if v.url.endswith("/issues/8601"))

    assert vaga.url == "https://github.com/frontendbr/vagas/issues/8601"
    assert vaga.titulo == "Estágio em Front-end (React)"
    assert vaga.empresa == "Acme Tecnologia"
    assert vaga.cidade == "Remoto"
    assert vaga.tipo == "estagio"
    assert vaga.descricao.startswith("## Nossa empresa")
    assert vaga.publicada_em == datetime(2026, 11, 20, 13, 2, 11, tzinfo=UTC)


def test_nao_guarda_nada_de_quem_publicou():
    for vaga in coletor(ApiFalsa()).coletar():
        assert "pessoa-exemplo" not in repr(vaga)


def test_issue_que_aparece_em_duas_labels_entra_uma_vez():
    urls = [v.url for v in coletor(ApiFalsa()).coletar()]

    assert len(urls) == len(set(urls))


def test_ignora_pull_request_senior_e_labels_contraditorias():
    urls = {v.url.rsplit("/", 1)[1] for v in coletor(ApiFalsa()).coletar()}

    assert not {"8605", "8590", "8596", "14090"} & urls


def test_sem_junior_so_pede_e_so_devolve_estagio():
    api = ApiFalsa()

    vagas = coletor(api, incluir_junior=False).coletar()

    assert {v.tipo for v in vagas} == {"estagio"}
    assert {r.url.params["labels"] for r in api.recebidas} == {"Estágio", "Estagiário"}


def test_limite_da_api_vira_coleta_parcial():
    with pytest.raises(ColetaParcial) as erro:
        coletor(ApiFalsa(falhar={"Júnior": 403})).coletar()

    assert len(erro.value.erros) == 2
    assert "frontendbr/vagas [Júnior]: limite da API do GitHub (403)" in erro.value.erros[0]
    assert {v.tipo for v in erro.value.vagas} == {"estagio"}


def test_repositorio_inexistente_vira_erro_claro():
    repo = Repositorio("ninguem/vagas", "Estágio", "Júnior")

    with pytest.raises(ColetaParcial) as erro:
        coletor(ApiFalsa(), repositorios=[repo]).coletar()

    assert erro.value.vagas == []
    assert erro.value.erros[0].endswith("repositório não encontrado (404)")


def test_resposta_fora_do_formato_vira_erro():
    def api(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"message": "formato novo"})

    def criar_cliente() -> ClienteHttp:
        return ClienteHttp(transport=httpx.MockTransport(api), dormir=lambda _: None)

    with pytest.raises(ColetaParcial, match="não é a lista de issues"):
        ColetorGitHub(repositorios=[FRONTENDBR], criar_cliente=criar_cliente).coletar()


@pytest.mark.parametrize(
    ("titulo", "esperado"),
    [
        (
            "[São Paulo, Brasil] Estagiário(a) de Dados na BTG Pactual",
            ("Estagiário(a) de Dados", "BTG Pactual", "São Paulo, Brasil"),
        ),
        ("[Remoto] Dev Júnior @ Acme Tech", ("Dev Júnior", "Acme Tech", "Remoto")),
        ("Estágio no Itaú", ("Estágio", "Itaú", None)),
        ("Estágio em Dados", ("Estágio em Dados", None, None)),
        ("[Remoto] Estágio no time de dados", ("Estágio no time de dados", None, "Remoto")),
        (
            "[Híbrido] Estágio na Empresa Com Um Nome Grande Demais Mesmo",
            ("Estágio na Empresa Com Um Nome Grande Demais Mesmo", None, "Híbrido"),
        ),
        ("[] Estágio   em  QA", ("Estágio em QA", None, None)),
    ],
)
def test_separar_titulo(titulo, esperado):
    assert separar_titulo(titulo) == esperado


def issue(titulo: str, *labels: str) -> dict:
    return {"title": titulo, "labels": [{"name": n} for n in labels]}


@pytest.mark.parametrize(
    ("dados", "incluir_junior", "esperado"),
    [
        (issue("Estágio em QA"), True, "estagio"),
        (issue("Dev Júnior", "Estágio"), True, "junior"),
        (issue("Dev Júnior"), False, None),
        (issue("Dev Sênior", "Estágio"), True, None),
        (issue("Desenvolvedor Front-end", "Estágio"), True, "estagio"),
        (issue("Desenvolvedor Front-end", "Júnior"), True, "junior"),
        (issue("Desenvolvedor Front-end", "Estágio", "Sênior"), True, None),
        (issue("Desenvolvedor Front-end", "Remoto"), True, None),
    ],
)
def test_tipo_vem_do_titulo_e_so_depois_das_labels(dados, incluir_junior, esperado):
    assert tipo_da_issue(dados, FRONTENDBR, incluir_junior) == esperado
