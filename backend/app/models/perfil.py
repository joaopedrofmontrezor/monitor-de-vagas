from datetime import datetime

from sqlalchemy import Boolean, CheckConstraint, DateTime, ForeignKey, String, func
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class Perfil(Base):
    __tablename__ = "perfis"
    __table_args__ = (CheckConstraint("tipo IN ('estagio', 'junior', 'edital')", name="tipo"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    usuario_id: Mapped[int] = mapped_column(
        ForeignKey("usuarios.id", ondelete="CASCADE"), unique=True
    )
    area: Mapped[str | None] = mapped_column(String(60))
    palavras_chave: Mapped[list[str]] = mapped_column(
        ARRAY(String(40)), default=list, server_default="{}"
    )
    cidade: Mapped[str | None] = mapped_column(String(120))
    aceita_remoto: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true")
    tipo: Mapped[str] = mapped_column(String(20), default="estagio", server_default="estagio")
    ativo: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true")
    atualizado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    def __repr__(self) -> str:
        return f"<Perfil {self.id} usuario={self.usuario_id}>"
