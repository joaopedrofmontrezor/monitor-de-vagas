from typing import Annotated

from fastapi import Cookie, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db import get_session
from app.models import Usuario
from app.repositories.estatisticas import EstatisticasRepository
from app.repositories.usuarios import UsuarioRepository
from app.repositories.vagas import VagaRepository
from app.services.auth import ler_token

COOKIE_SESSAO = "sessao"

get_db = get_session


def get_vaga_repository(db: Annotated[Session, Depends(get_db)]) -> VagaRepository:
    return VagaRepository(db)


def get_estatisticas_repository(
    db: Annotated[Session, Depends(get_db)],
) -> EstatisticasRepository:
    return EstatisticasRepository(db)


def get_usuario_atual(
    db: Annotated[Session, Depends(get_db)],
    sessao: Annotated[str | None, Cookie(include_in_schema=False)] = None,
) -> Usuario:
    usuario_id = ler_token(sessao) if sessao else None
    usuario = UsuarioRepository(db).por_id(usuario_id) if usuario_id is not None else None
    if usuario is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Faça login para continuar")
    return usuario


UsuarioAtual = Annotated[Usuario, Depends(get_usuario_atual)]


__all__ = [
    "COOKIE_SESSAO",
    "UsuarioAtual",
    "get_db",
    "get_estatisticas_repository",
    "get_usuario_atual",
    "get_vaga_repository",
]
