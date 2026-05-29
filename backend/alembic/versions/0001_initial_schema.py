"""Initial schema

Revision ID: 0001
Revises:
Create Date: 2025-01-01 00:00:00.000000
"""
from typing import Sequence, Union

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
from alembic import op

revision: str = "0001"
down_revision: Union[str, None] = None
branch_labels: Union[Sequence[str], None] = None
depends_on: Union[Sequence[str], None] = None


def upgrade() -> None:
    # Habilitar pgcrypto para gen_random_uuid() si se usa como server_default
    op.execute("CREATE EXTENSION IF NOT EXISTS pgcrypto")

    # ── sesiones ──────────────────────────────────────────────────────────────
    op.create_table(
        "sesiones",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("telefono_whatsapp", sa.String(20), nullable=False),
        sa.Column("cedula", sa.String(20), nullable=True),
        sa.Column("paso", sa.String(50), nullable=False, server_default="saludo"),
        sa.Column("paso_temporal", postgresql.JSONB(), nullable=False, server_default="{}"),
        sa.Column("autenticado", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("creada_en", sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("expira_en", sa.TIMESTAMP(timezone=True), nullable=False),
        sa.Column("ultimo_mensaje", sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.text("now()")),
    )
    op.create_index("ix_sesiones_telefono_whatsapp", "sesiones", ["telefono_whatsapp"], unique=True)
    op.create_index("ix_sesiones_cedula", "sesiones", ["cedula"])

    # ── solicitudes ───────────────────────────────────────────────────────────
    op.create_table(
        "solicitudes",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("cedula", sa.String(20), nullable=False),
        sa.Column("tipo", sa.String(100), nullable=False),
        sa.Column("descripcion", sa.Text(), nullable=True),
        sa.Column("estado", sa.String(50), nullable=False, server_default="pendiente"),
        sa.Column("archivo_pdf_path", sa.String(500), nullable=True),
        sa.Column("creada_en", sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("actualizada_en", sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.text("now()")),
    )
    op.create_index("ix_solicitudes_cedula", "solicitudes", ["cedula"])
    op.create_index("ix_solicitudes_estado", "solicitudes", ["estado"])

    # ── conversaciones ────────────────────────────────────────────────────────
    op.create_table(
        "conversaciones",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("cedula", sa.String(20), nullable=False),
        sa.Column("telefono_whatsapp", sa.String(20), nullable=False),
        sa.Column("rol", sa.String(10), nullable=False),
        sa.Column("contenido", sa.Text(), nullable=False),
        sa.Column("metadata_extra", postgresql.JSONB(), nullable=True),
        sa.Column("timestamp", sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.text("now()")),
    )
    op.create_index("ix_conversaciones_cedula", "conversaciones", ["cedula"])
    op.create_index("ix_conversaciones_telefono", "conversaciones", ["telefono_whatsapp"])
    op.create_index("ix_conversaciones_timestamp", "conversaciones", ["timestamp"])

    # ── admins ────────────────────────────────────────────────────────────────
    op.create_table(
        "admins",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("email", sa.String(255), nullable=False),
        sa.Column("hashed_password", sa.String(255), nullable=False),
        sa.Column("rol", sa.String(50), nullable=False),
        sa.Column("activo", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column("creado_en", sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("ultimo_login", sa.TIMESTAMP(timezone=True), nullable=True),
    )
    op.create_index("ix_admins_email", "admins", ["email"], unique=True)


def downgrade() -> None:
    op.drop_table("admins")
    op.drop_table("conversaciones")
    op.drop_table("solicitudes")
    op.drop_table("sesiones")
    op.execute("DROP EXTENSION IF EXISTS pgcrypto")
