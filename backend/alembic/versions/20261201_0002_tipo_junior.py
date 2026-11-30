from collections.abc import Sequence

from alembic import op

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.drop_constraint(op.f("ck_vagas_tipo"), "vagas", type_="check")
    op.create_check_constraint(
        op.f("ck_vagas_tipo"), "vagas", "tipo IN ('estagio', 'junior', 'edital')"
    )


def downgrade() -> None:
    op.execute("DELETE FROM vagas WHERE tipo = 'junior'")
    op.drop_constraint(op.f("ck_vagas_tipo"), "vagas", type_="check")
    op.create_check_constraint(op.f("ck_vagas_tipo"), "vagas", "tipo IN ('estagio', 'edital')")
