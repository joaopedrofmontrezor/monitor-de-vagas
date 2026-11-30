from fastapi import Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

CAMPOS_REMOVIDOS = ("input", "ctx", "url")


def sem_valores_enviados(erros: list[dict]) -> list[dict]:
    return [{k: v for k, v in erro.items() if k not in CAMPOS_REMOVIDOS} for erro in erros]


async def erro_de_validacao(_: Request, exc: RequestValidationError) -> JSONResponse:
    detalhes = sem_valores_enviados(list(exc.errors()))
    return JSONResponse(status_code=422, content={"detail": jsonable_encoder(detalhes)})
