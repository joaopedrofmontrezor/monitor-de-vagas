import re
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

TAMANHO_MINIMO_SENHA = 8
_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class _ComEmail(BaseModel):
    email: str = Field(max_length=254, examples=["ana@exemplo.com"])

    @field_validator("email")
    @classmethod
    def _email_valido(cls, valor: str) -> str:
        valor = valor.strip().lower()
        if not _EMAIL.match(valor):
            raise ValueError("e-mail inválido")
        return valor


class CadastroEntrada(_ComEmail):
    senha: str = Field(min_length=TAMANHO_MINIMO_SENHA, max_length=128)


class LoginEntrada(_ComEmail):
    senha: str = Field(min_length=1, max_length=128)


class UsuarioSaida(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    telegram_vinculado: bool
    criado_em: datetime

    @classmethod
    def de(cls, usuario) -> "UsuarioSaida":
        return cls(
            id=usuario.id,
            email=usuario.email,
            telegram_vinculado=usuario.telegram_chat_id is not None,
            criado_em=usuario.criado_em,
        )
