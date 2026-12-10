import json
from pathlib import Path
from urllib.parse import parse_qsl, urlsplit

import httpx
import pytest
from sqlalchemy import select

from app.coletores.github import ColetorGitHub
from app.coletores.greenhouse import ColetorGreenhouse
from app.coletores.http import ClienteHttp
from app.models import Vaga
from app.services.pipeline import executar_coletor

pytestmark = pytest.mark.integracao

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"
ROTAS_GITHUB = {
    (urlsplit(url).path, tuple(sorted(parse_qsl(urlsplit(url).query)))): arquivo
    for url, arquivo in json.loads(
        (FIXTURES / "github" / "rotas.json").read_text(encoding="utf-8")
    ).items()
}


def servidor(request: httpx.Request) -> httpx.Response:
    if request.url.host == "api.github.com":
        chave = (request.url.path, tuple(sorted(parse_qsl(request.url.query.decode()))))
        return httpx.Response(200, content=(FIXTURES / "github" / ROTAS_GITHUB[chave]).read_bytes())
    lista = json.loads(
        (FIXTURES / "greenhouse" / "btgpactual_jobs.json").read_text(encoding="utf-8")
    )
    if request.url.path.endswith("/jobs"):
        return httpx.Response(200, json=lista)
    id_vaga = int(request.url.path.rsplit("/", 1)[1])
    return httpx.Response(200, json=next(j for j in lista["jobs"] if j["id"] == id_vaga))


def cliente() -> ClienteHttp:
    return ClienteHttp(transport=httpx.MockTransport(servidor), intervalo_por_dominio=0)


def test_pipeline_grava_as_vagas_do_github_normalizadas(sessao):
    resultado = executar_coletor(ColetorGitHub(criar_cliente=cliente), sessao)

    assert (resultado.total_coletadas, resultado.novas, resultado.erro) == (6, 6, None)
    vagas = {v.url.rsplit("/", 1)[1]: v for v in sessao.scalars(select(Vaga))}
    assert vagas["8601"].remoto is True
    assert vagas["8601"].cidade is None
    assert vagas["14102"].cidade == "Recife - PE"
    assert vagas["14102"].descricao == "Atividades: APIs com\nFastAPI\ne PostgreSQL."
    assert vagas["14105"].cidade == "Belo Horizonte - MG"
    assert vagas["14105"].tipo == "junior"


def test_vaga_presente_nas_duas_fontes_aparece_uma_vez_so(sessao):
    greenhouse = ColetorGreenhouse({"btgpactual": "BTG Pactual"}, criar_cliente=cliente)

    primeira = executar_coletor(greenhouse, sessao)
    segunda = executar_coletor(ColetorGitHub(criar_cliente=cliente), sessao)

    assert segunda.duplicadas == 1
    assert segunda.novas == segunda.total_coletadas - 1
    threat = sessao.scalars(
        select(Vaga).where(Vaga.titulo == "Estagiário(a) de Threat Intelligence")
    ).all()
    assert len(threat) == 1
    assert threat[0].fonte == "greenhouse"
    assert primeira.novas + segunda.novas == len(sessao.scalars(select(Vaga)).all())
