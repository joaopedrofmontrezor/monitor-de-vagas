from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0004"
down_revision: str | None = "0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "perfis",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("usuario_id", sa.Integer(), nullable=False),
        sa.Column("area", sa.String(length=60), nullable=True),
        sa.Column(
            "palavras_chave",
            postgresql.ARRAY(sa.String(length=40)),
            server_default="{}",
            nullable=False,
        ),
        sa.Column("cidade", sa.String(length=120), nullable=True),
        sa.Column("aceita_remoto", sa.Boolean(), server_default="true", nullable=False),
        sa.Column("tipo", sa.String(length=20), server_default="estagio", nullable=False),
        sa.Column("ativo", sa.Boolean(), server_default="true", nullable=False),
        sa.Column(
            "atualizado_em",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint("tipo IN ('estagio', 'junior', 'edital')", name=op.f("ck_perfis_tipo")),
        sa.ForeignKeyConstraint(
            ["usuario_id"],
            ["usuarios.id"],
            name=op.f("fk_perfis_usuario_id_usuarios"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_perfis")),
        sa.UniqueConstraint("usuario_id", name=op.f("uq_perfis_usuario_id")),
    )


def downgrade() -> None:
    op.drop_table("perfis")
