"""Unique parcial sobre solicitudes pendientes/en_proceso por (cedula, tipo)

Revision ID: 0003
Revises: 0002
Create Date: 2026-05-26 00:00:00.000000

Evita solicitudes duplicadas del mismo empleado para el mismo tipo cuando
todavía hay un trámite vivo (estado en 'pendiente' o 'en_proceso').
"""
from collections.abc import Sequence

from alembic import op

revision: str = "0003"
down_revision: str | None = "0002"
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None


def upgrade() -> None:
    op.execute(
        """
        CREATE UNIQUE INDEX uq_solicitudes_pendientes_cedula_tipo
        ON solicitudes (cedula, tipo)
        WHERE estado IN ('pendiente', 'en_proceso')
        """
    )


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS uq_solicitudes_pendientes_cedula_tipo")
