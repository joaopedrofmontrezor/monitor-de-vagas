from datetime import UTC, datetime, timedelta

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

from app.config import Settings, settings

ALGORITMO = "HS256"
SEGREDO_DE_DESENVOLVIMENTO = "segredo-de-desenvolvimento-nao-use-fora-do-ambiente-local"
TAMANHO_MINIMO_SEGREDO = 32

_hasher = PasswordHasher()
_HASH_FALSO = _hasher.hash("senha-que-ninguem-usa")


class SegredoInseguro(RuntimeError):
    pass


def gerar_hash(senha: str) -> str:
    return _hasher.hash(senha)


def senha_confere(senha_hash: str | None, senha: str) -> bool:
    try:
        return _hasher.verify(senha_hash or _HASH_FALSO, senha) and senha_hash is not None
    except (VerificationError, InvalidHashError):
        return False


def chave_jwt(config: Settings = settings) -> str:
    if config.ambiente == "local" and not config.jwt_segredo:
        return SEGREDO_DE_DESENVOLVIMENTO
    if len(config.jwt_segredo) < TAMANHO_MINIMO_SEGREDO:
        raise SegredoInseguro(
            f"JWT_SEGREDO precisa de {TAMANHO_MINIMO_SEGREDO}+ caracteres fora do ambiente local"
        )
    return config.jwt_segredo


def duracao_sessao(config: Settings = settings) -> timedelta:
    return timedelta(hours=config.sessao_horas)


def criar_token(usuario_id: int, agora: datetime | None = None, config: Settings = settings) -> str:
    emitido = agora or datetime.now(UTC)
    dados = {"sub": str(usuario_id), "iat": emitido, "exp": emitido + duracao_sessao(config)}
    return jwt.encode(dados, chave_jwt(config), algorithm=ALGORITMO)


def ler_token(token: str, config: Settings = settings) -> int | None:
    try:
        dados = jwt.decode(
            token, chave_jwt(config), algorithms=[ALGORITMO], options={"require": ["exp", "sub"]}
        )
        return int(dados["sub"])
    except (jwt.PyJWTError, ValueError):
        return None
