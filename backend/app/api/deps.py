from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import APIKeyCookie
from sqlalchemy.orm import Session

from app.db import get_session
from app.repositories.usuarios import UsuarioRepository
from app.repositories.vagas import VagaRepository
from app.services.auth import ler_token

COOKIE_SESSAO = "sessao"

get_db = get_session

_cookie_sessao = APIKeyCookie(name=COOKIE_SESSAO, auto_error=False)


def get_usuario_atual(
    token: Annotated[str | None, Depends(_cookie_sessao)],
    db: Annotated[Session, Depends(get_db)],
):
    usuario_id = ler_token(token) if token else None
    usuario = UsuarioRepository(db).por_id(usuario_id) if usuario_id is not None else None
    if usuario is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Sem sessão ou sessão expirada")
    return usuario


UsuarioAtual = Annotated[object, Depends(get_usuario_atual)]


def get_vaga_repository(db: Annotated[Session, Depends(get_db)]) -> VagaRepository:
    return VagaRepository(db)


__all__ = ["COOKIE_SESSAO", "UsuarioAtual", "get_db", "get_usuario_atual", "get_vaga_repository"]
