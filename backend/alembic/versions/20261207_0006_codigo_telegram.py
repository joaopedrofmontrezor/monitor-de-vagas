from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0006"
down_revision: str | None = "0005"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("usuarios", sa.Column("telegram_codigo", sa.String(length=6), nullable=True))
    op.add_column(
        "usuarios",
        sa.Column("telegram_codigo_expira_em", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_unique_constraint(
        op.f("uq_usuarios_telegram_codigo"), "usuarios", ["telegram_codigo"]
    )


def downgrade() -> None:
    op.drop_constraint(op.f("uq_usuarios_telegram_codigo"), "usuarios", type_="unique")
    op.drop_column("usuarios", "telegram_codigo_expira_em")
    op.drop_column("usuarios", "telegram_codigo")
