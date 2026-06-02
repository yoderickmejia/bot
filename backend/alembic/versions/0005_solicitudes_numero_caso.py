"""Agrega numero_caso (código corto legible) a solicitudes

Revision ID: 0005
Revises: 0004
Create Date: 2026-05-30 20:00:00.000000

El UUID `id` es ilegible en WhatsApp. `numero_caso` es un código corto
(8 caracteres, alfabeto sin ambiguos) que se muestra al empleado. Nullable
porque las filas anteriores a esta migración no lo tienen; único para las nuevas.
"""
from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa

revision: str = "0005"
down_revision: str | None = "0004"
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "solicitudes",
        sa.Column("numero_caso", sa.String(length=12), nullable=True),
    )
    op.create_index(
        "ix_solicitudes_numero_caso",
        "solicitudes",
        ["numero_caso"],
        unique=True,
    )


def downgrade() -> None:
    op.drop_index("ix_solicitudes_numero_caso", table_name="solicitudes")
    op.drop_column("solicitudes", "numero_caso")
