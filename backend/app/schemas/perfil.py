import re
from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints, field_validator

from app.coletores.base import TIPOS_VAGA
from app.services.deduplicacao import normalizar_texto
from app.services.normalizacao import normalizar_cidade

MAX_PALAVRAS_CHAVE = 10
TAMANHO_MAXIMO_PALAVRA = 40

PalavraChave = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=TAMANHO_MAXIMO_PALAVRA)
]


class PerfilEntrada(BaseModel):
    area: str | None = Field(default=None, max_length=60, examples=["Dados"])
    palavras_chave: list[PalavraChave] = Field(
        default_factory=list, max_length=MAX_PALAVRAS_CHAVE, examples=[["python", "dados"]]
    )
    cidade: str | None = Field(default=None, max_length=120, examples=["São Paulo"])
    aceita_remoto: bool = True
    tipo: str = Field(default="estagio", examples=["estagio"])
    ativo: bool = True

    @field_validator("area")
    @classmethod
    def _area(cls, valor: str | None) -> str | None:
        return re.sub(r"\s+", " ", valor).strip() or None if valor else None

    @field_validator("palavras_chave")
    @classmethod
    def _sem_repetidas(cls, palavras: list[str]) -> list[str]:
        vistas: dict[str, str] = {}
        for palavra in palavras:
            vistas.setdefault(normalizar_texto(palavra), re.sub(r"\s+", " ", palavra))
        return list(vistas.values())

    @field_validator("cidade")
    @classmethod
    def _cidade(cls, valor: str | None) -> str | None:
        return normalizar_cidade(valor)

    @field_validator("tipo")
    @classmethod
    def _tipo(cls, valor: str) -> str:
        if valor not in TIPOS_VAGA:
            raise ValueError(f"tipo deve ser um de {', '.join(TIPOS_VAGA)}")
        return valor


class PerfilSaida(BaseModel):
    area: str | None
    palavras_chave: list[str]
    cidade: str | None
    aceita_remoto: bool
    tipo: str
    ativo: bool
    configurado: bool = Field(description="false = o usuário ainda não salvou o perfil")
    atualizado_em: datetime | None


PERFIL_PADRAO = PerfilSaida(
    area=None,
    palavras_chave=[],
    cidade=None,
    aceita_remoto=True,
    tipo="estagio",
    ativo=True,
    configurado=False,
    atualizado_em=None,
)
