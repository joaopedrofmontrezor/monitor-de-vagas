from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.api.deps import COOKIE_SESSAO, UsuarioAtual, get_db
from app.config import settings
from app.repositories.usuarios import EmailJaCadastrado, UsuarioRepository
from app.schemas.usuario import CadastroEntrada, LoginEntrada, UsuarioSaida
from app.services.auth import criar_token, duracao_sessao, gerar_hash, senha_confere

router = APIRouter(prefix="/auth", tags=["auth"])

Banco = Annotated[Session, Depends(get_db)]


@router.post(
    "/cadastro",
    status_code=status.HTTP_201_CREATED,
    summary="Cria a conta",
    responses={409: {"description": "E-mail já cadastrado"}},
)
def cadastrar(dados: CadastroEntrada, db: Banco) -> UsuarioSaida:
    try:
        usuario = UsuarioRepository(db).criar(dados.email, gerar_hash(dados.senha))
    except EmailJaCadastrado:
        raise HTTPException(status.HTTP_409_CONFLICT, "E-mail já cadastrado") from None
    db.commit()
    return UsuarioSaida.de(usuario)


@router.post(
    "/login",
    summary="Entra e recebe o cookie de sessão (httpOnly)",
    responses={401: {"description": "E-mail ou senha incorretos"}},
)
def entrar(dados: LoginEntrada, db: Banco, resposta: Response) -> UsuarioSaida:
    usuario = UsuarioRepository(db).por_email(dados.email)
    if not senha_confere(usuario.senha_hash if usuario else None, dados.senha):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "E-mail ou senha incorretos")
    resposta.set_cookie(
        COOKIE_SESSAO,
        criar_token(usuario.id),
        max_age=int(duracao_sessao().total_seconds()),
        httponly=True,
        secure=settings.ambiente != "local",
        samesite="lax",
    )
    return UsuarioSaida.de(usuario)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT, summary="Apaga o cookie")
def sair(resposta: Response) -> None:
    resposta.delete_cookie(
        COOKIE_SESSAO, httponly=True, secure=settings.ambiente != "local", samesite="lax"
    )


@router.get(
    "/eu",
    summary="Quem está logado",
    responses={401: {"description": "Sem sessão ou sessão expirada"}},
)
def eu(usuario: UsuarioAtual) -> UsuarioSaida:
    return UsuarioSaida.de(usuario)
