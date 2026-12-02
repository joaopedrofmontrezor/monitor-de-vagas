from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class AlertaEnviado(Base):
    __tablename__ = "alertas_enviados"
    __table_args__ = (UniqueConstraint("usuario_id", "vaga_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id", ondelete="CASCADE"))
    vaga_id: Mapped[int] = mapped_column(ForeignKey("vagas.id", ondelete="CASCADE"))
    criado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )
    telegram_enviado_em: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    email_enviado_em: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    def __repr__(self) -> str:
        return f"<AlertaEnviado usuario={self.usuario_id} vaga={self.vaga_id}>"
