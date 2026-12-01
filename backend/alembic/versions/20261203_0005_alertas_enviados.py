from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0005"
down_revision: str | None = "0004"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "alertas_enviados",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("usuario_id", sa.Integer(), nullable=False),
        sa.Column("vaga_id", sa.Integer(), nullable=False),
        sa.Column(
            "criado_em", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False
        ),
        sa.Column("telegram_enviado_em", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(
            ["usuario_id"],
            ["usuarios.id"],
            name=op.f("fk_alertas_enviados_usuario_id_usuarios"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["vaga_id"],
            ["vagas.id"],
            name=op.f("fk_alertas_enviados_vaga_id_vagas"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_alertas_enviados")),
        sa.UniqueConstraint("usuario_id", "vaga_id", name=op.f("uq_alertas_enviados_usuario_id")),
    )
    op.create_index(
        op.f("ix_alertas_enviados_criado_em"), "alertas_enviados", ["criado_em"], unique=False
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_alertas_enviados_criado_em"), table_name="alertas_enviados")
    op.drop_table("alertas_enviados")
