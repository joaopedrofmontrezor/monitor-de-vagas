import logging
import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from app.coletores.base import ColetaParcial, VagaColetada
from app.coletores.http import PASTA_CACHE_PADRAO, ClienteHttp, ErroHttp
from app.coletores.niveis import nivel_do_titulo, tipo_pelo_nivel
from app.services.deduplicacao import normalizar_texto

log = logging.getLogger(__name__)

URL_API = "https://api.github.com/repos"
POR_PAGINA = 100


@dataclass(frozen=True)
class Repositorio:
    nome: str
    label_estagio: str
    label_junior: str


REPOSITORIOS_PADRAO = (
    Repositorio("frontendbr/vagas", label_estagio="Estágio", label_junior="Júnior"),
    Repositorio("backend-br/vagas", label_estagio="Estagiário", label_junior="Júnior"),
)

_LOCAL = re.compile(r"^\s*\[([^\]]*)\]\s*")
_EMPRESA = re.compile(r"^(?P<titulo>.+?)\s+(?:na|no|@)\s+(?P<empresa>[A-Z0-9][^\[\]@]*)$")
MAX_PALAVRAS_EMPRESA = 5


def criar_cliente_padrao() -> ClienteHttp:
    return ClienteHttp(pasta_cache=PASTA_CACHE_PADRAO)


def separar_titulo(texto: str) -> tuple[str, str | None, str | None]:
    local = None
    if achado := _LOCAL.match(texto):
        local = achado.group(1).strip() or None
        texto = texto[achado.end() :]
    texto = re.sub(r"\s+", " ", texto).strip()
    empresa = None
    if (achado := _EMPRESA.match(texto)) and len(achado["empresa"].split()) <= MAX_PALAVRAS_EMPRESA:
        texto, empresa = achado["titulo"].strip(), achado["empresa"].strip()
    return texto, empresa, local


def tipo_da_issue(issue: dict[str, Any], repo: Repositorio, incluir_junior: bool) -> str | None:
    nivel = nivel_do_titulo(issue.get("title"))
    if nivel is None:
        nivel = _nivel_pelas_labels(issue, repo)
    return tipo_pelo_nivel(nivel, incluir_junior)


def _nivel_pelas_labels(issue: dict[str, Any], repo: Repositorio) -> str | None:
    labels = [label.get("name") for label in issue.get("labels") or [] if isinstance(label, dict)]
    if any(nivel_do_titulo(label) == "acima" for label in labels):
        return None
    normalizadas = {normalizar_texto(label) for label in labels}
    if normalizar_texto(repo.label_estagio) in normalizadas:
        return "estagio"
    if normalizar_texto(repo.label_junior) in normalizadas:
        return "junior"
    return None


class ColetorGitHub:
    nome = "github"
    intervalo_horas = 6

    def __init__(
        self,
        repositorios: Sequence[Repositorio] = REPOSITORIOS_PADRAO,
        criar_cliente: Callable[[], ClienteHttp] = criar_cliente_padrao,
        incluir_junior: bool = True,
    ) -> None:
        self.repositorios = tuple(repositorios)
        self.incluir_junior = incluir_junior
        self._criar_cliente = criar_cliente

    def coletar(self) -> list[VagaColetada]:
        vagas: dict[str, VagaColetada] = {}
        erros: list[str] = []
        with self._criar_cliente() as cliente:
            for repo in self.repositorios:
                for label in self._labels(repo):
                    try:
                        issues = self._issues(cliente, repo, label)
                    except (ErroHttp, ValueError) as exc:
                        log.warning("github %s [%s]: %s", repo.nome, label, exc)
                        erros.append(f"{repo.nome} [{label}]: {_motivo(exc)}")
                        continue
                    for issue in issues:
                        vaga = _para_vaga(issue, repo, self.incluir_junior)
                        if vaga is not None:
                            vagas.setdefault(vaga.url, vaga)
        log.info("github: %d vagas em %d repositórios", len(vagas), len(self.repositorios))
        if erros:
            raise ColetaParcial(list(vagas.values()), erros)
        return list(vagas.values())

    def _labels(self, repo: Repositorio) -> list[str]:
        if self.incluir_junior:
            return [repo.label_estagio, repo.label_junior]
        return [repo.label_estagio]

    def _issues(self, cliente: ClienteHttp, repo: Repositorio, label: str) -> list[Any]:
        resposta = cliente.get_json(
            f"{URL_API}/{repo.nome}/issues",
            params={"state": "open", "labels": label, "per_page": POR_PAGINA},
        )
        if not isinstance(resposta, list):
            raise ValueError("resposta não é a lista de issues")
        return resposta


def _para_vaga(issue: Any, repo: Repositorio, incluir_junior: bool) -> VagaColetada | None:
    if not isinstance(issue, dict) or "pull_request" in issue:
        return None
    if not issue.get("html_url") or not issue.get("title"):
        return None
    tipo = tipo_da_issue(issue, repo, incluir_junior)
    if tipo is None:
        return None
    titulo, empresa, local = separar_titulo(issue["title"])
    if not titulo:
        return None
    return VagaColetada(
        fonte="github",
        tipo=tipo,
        url=issue["html_url"],
        titulo=titulo,
        empresa=empresa,
        cidade=local,
        descricao=issue.get("body") or "",
        publicada_em=_data(issue.get("created_at")),
    )


def _data(valor: Any) -> datetime | None:
    if not isinstance(valor, str):
        return None
    try:
        return datetime.fromisoformat(valor)
    except ValueError:
        return None


def _motivo(exc: Exception) -> str:
    if isinstance(exc, ErroHttp) and exc.status in (403, 429):
        return f"limite da API do GitHub ({exc.status}); tenta de novo na próxima coleta"
    if isinstance(exc, ErroHttp) and exc.status == 404:
        return "repositório não encontrado (404)"
    return str(exc)
