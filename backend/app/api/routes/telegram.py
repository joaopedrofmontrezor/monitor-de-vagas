from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import UsuarioAtual, get_db
from app.config import settings
from app.schemas.telegram import CodigoTelegram
from app.services.vinculo_telegram import agora_utc, desvincular, gerar_codigo

router = APIRouter(prefix="/telegram", tags=["telegram"])

Banco = Annotated[Session, Depends(get_db)]


@router.post(
    "/codigo",
    summary="Gera o código de 6 dígitos para conectar o Telegram",
    description=(
        "O código vale 10 minutos. A pessoa manda `/start 123456` para o bot e o worker "
        "grava o chat dela na conta. Gerar de novo troca o código anterior."
    ),
    responses={
        401: {"description": "Sem sessão ou sessão expirada"},
        503: {"description": "O servidor não tem TELEGRAM_BOT_TOKEN"},
    },
)
def novo_codigo(usuario: UsuarioAtual, db: Banco) -> CodigoTelegram:
    if not settings.telegram_bot_token:
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE, "O Telegram não está configurado no servidor"
        )
    gerar_codigo(db, usuario, agora_utc())
    db.commit()
    bot = settings.telegram_bot_usuario.lstrip("@") or None
    return CodigoTelegram(
        codigo=usuario.telegram_codigo,
        expira_em=usuario.telegram_codigo_expira_em,
        bot=bot,
        link=f"https://t.me/{bot}?start={usuario.telegram_codigo}" if bot else None,
    )


@router.delete(
    "",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Desconecta o Telegram da conta",
    responses={401: {"description": "Sem sessão ou sessão expirada"}},
)
def desconectar(usuario: UsuarioAtual, db: Banco) -> None:
    desvincular(db, usuario)
    db.commit()
