from functools import lru_cache

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

DRIVER_DO_BANCO = "postgresql+psycopg"
ESQUEMAS_SEM_DRIVER = ("postgres://", "postgresql://")


def com_driver_psycopg(url: str) -> str:
    for esquema in ESQUEMAS_SEM_DRIVER:
        if url.startswith(esquema):
            return f"{DRIVER_DO_BANCO}://{url.removeprefix(esquema)}"
    return url


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=("../.env", ".env"), env_file_encoding="utf-8", extra="ignore"
    )

    ambiente: str = "local"
    log_level: str = "INFO"
    database_url: str = "postgresql+psycopg://monitor:monitor@localhost:5432/monitor_vagas"

    telegram_bot_token: str = ""
    telegram_bot_usuario: str = ""
    telegram_intervalo_segundos: int = 5

    smtp_host: str = ""
    smtp_porta: int = 1025
    smtp_usuario: str = ""
    smtp_senha: str = ""
    smtp_starttls: bool = False
    email_remetente: str = "Monitor de Vagas <alertas@monitor-de-vagas.local>"
    resumo_hora: int = 8
    site_url: str = "http://localhost:3000"

    jwt_segredo: str = ""
    sessao_horas: int = 24

    coleta_intervalo_horas: int | None = None

    greenhouse_empresas: str = ""
    greenhouse_incluir_junior: bool = False

    @field_validator("database_url")
    @classmethod
    def _usar_psycopg(cls, valor: str) -> str:
        return com_driver_psycopg(valor)


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
