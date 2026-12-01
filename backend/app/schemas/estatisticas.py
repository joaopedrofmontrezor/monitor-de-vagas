from datetime import date, datetime

from pydantic import BaseModel, Field


class TotalPorDia(BaseModel):
    dia: date
    total: int


class TotalPorGrupo(BaseModel):
    nome: str
    total: int


class Estatisticas(BaseModel):
    total_vagas: int
    total_alertas: int = Field(description="Linhas de alertas_enviados (com ou sem Telegram)")
    total_usuarios: int
    ultima_coleta: datetime | None = Field(description="Fim da última coleta terminada")
    vagas_por_dia: list[TotalPorDia] = Field(
        description="Últimos 30 dias pelo dia da coleta (fuso de São Paulo), com zeros"
    )
    vagas_por_fonte: list[TotalPorGrupo]
    vagas_por_tipo: list[TotalPorGrupo]
    vagas_por_area: list[TotalPorGrupo] = Field(
        description="Área deduzida do título (Dados, Desenvolvimento, Produto e design...)"
    )
