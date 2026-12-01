from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.deps import get_estatisticas_repository
from app.repositories.estatisticas import EstatisticasRepository
from app.schemas.estatisticas import Estatisticas

router = APIRouter(prefix="/stats", tags=["stats"])


@router.get(
    "",
    summary="Números do painel",
    description=(
        "Totais de vagas, alertas e usuários; vagas por dia (30 dias), por fonte, por tipo "
        "e por área. Público: não mostra nada de nenhum usuário."
    ),
)
def estatisticas(
    repositorio: Annotated[EstatisticasRepository, Depends(get_estatisticas_repository)],
) -> Estatisticas:
    return repositorio.calcular()
