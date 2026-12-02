from datetime import datetime

from pydantic import BaseModel, Field


class CodigoTelegram(BaseModel):
    codigo: str = Field(examples=["123456"])
    expira_em: datetime
    bot: str | None = Field(description="Usuário do bot, sem @ (vazio se não configurado)")
    link: str | None = Field(description="Abre o bot já com o /start e o código")
