"""Soft delete en sesiones: agrega terminada_en y partial unique index

Revision ID: 0004
Revises: 0003
Create Date: 2026-05-28 14:00:00.000000

Antes la fila de una sesión se borraba al revocar o expirar, lo que rompía
las KPIs históricas (sesiones de hoy, tiempo promedio). Ahora:
- terminada_en NULL → sesión viva.
- terminada_en NOT NULL → terminada (revocada o expirada).

Reemplaza el UNIQUE total sobre telefono_whatsapp por un partial unique:
una sola sesión viva por teléfono, pero se permiten N filas terminadas.
"""
from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa

revision: str = "0004"
down_revision: str | None = "0003"
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "sesiones",
        sa.Column("terminada_en", sa.TIMESTAMP(timezone=True), nullable=True),
    )
    op.drop_index("ix_sesiones_telefono_whatsapp", table_name="sesiones")
    op.create_index(
        "ix_sesiones_telefono_whatsapp",
        "sesiones",
        ["telefono_whatsapp"],
        unique=False,
    )
    op.execute(
        """
        CREATE UNIQUE INDEX uq_sesiones_telefono_activa
        ON sesiones (telefono_whatsapp)
        WHERE terminada_en IS NULL
        """
    )


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS uq_sesiones_telefono_activa")
    op.drop_index("ix_sesiones_telefono_whatsapp", table_name="sesiones")
    op.create_index(
        "ix_sesiones_telefono_whatsapp",
        "sesiones",
        ["telefono_whatsapp"],
        unique=True,
    )
    op.drop_column("sesiones", "terminada_en")
