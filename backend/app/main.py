from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError

from app.api.erros import erro_de_validacao
from app.api.routes import auth, health, perfil, stats, telegram, vagas

app = FastAPI(
    title="Monitor de Vagas",
    description="Coleta vagas de estágio, cruza com o perfil do usuário e envia alertas.",
    version="0.1.0",
)

app.add_exception_handler(RequestValidationError, erro_de_validacao)

app.include_router(health.router)
app.include_router(auth.router)
app.include_router(perfil.router)
app.include_router(telegram.router)
app.include_router(vagas.router)
app.include_router(stats.router)
