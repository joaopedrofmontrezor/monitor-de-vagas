import re
from collections.abc import Iterable
from functools import lru_cache
from typing import Protocol

from app.services.deduplicacao import normalizar_texto


class VagaParaMatching(Protocol):
    tipo: str
    titulo: str
    descricao: str
    cidade: str | None
    remoto: bool


class PerfilParaMatching(Protocol):
    tipo: str
    cidade: str | None
    aceita_remoto: bool
    palavras_chave: list[str]


@lru_cache(maxsize=1024)
def _padrao(palavra: str) -> re.Pattern[str] | None:
    normalizada = normalizar_texto(palavra)
    if not normalizada:
        return None
    return re.compile(rf"(?<![a-z0-9]){re.escape(normalizada)}(?![a-z0-9])")


def tem_palavra_chave(texto: str, palavras: Iterable[str]) -> bool:
    normalizado = normalizar_texto(texto)
    return any((padrao := _padrao(p)) and padrao.search(normalizado) for p in palavras)


def local_combina(vaga: VagaParaMatching, perfil: PerfilParaMatching) -> bool:
    if vaga.remoto and perfil.aceita_remoto:
        return True
    if perfil.cidade is None:
        return not vaga.remoto
    return normalizar_texto(vaga.cidade) == normalizar_texto(perfil.cidade)


def vaga_combina(vaga: VagaParaMatching, perfil: PerfilParaMatching) -> bool:
    if vaga.tipo != perfil.tipo or not local_combina(vaga, perfil):
        return False
    return tem_palavra_chave(f"{vaga.titulo}\n{vaga.descricao or ''}", perfil.palavras_chave)
