import uuid
from datetime import datetime
from typing import Any
from sqlalchemy import Boolean, DateTime, String, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base


class Sesion(Base):
    """Sesión de un empleado autenticado en el chatbot WhatsApp.

    Timeout deslizante de 20 minutos (expira_en se actualiza con cada mensaje).
    Timeout absoluto de 8 horas desde creada_en (seguridad).
    """

    __tablename__ = "sesiones"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    telefono_whatsapp: Mapped[str] = mapped_column(
        String(20),
        unique=True,
        index=True,
        nullable=False,
    )
    cedula: Mapped[str | None] = mapped_column(
        String(20),
        index=True,
        nullable=True,
    )
    paso: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="saludo",
        comment="Estado del FSM de autenticación: saludo|esperando_cedula|esperando_numero|autenticado",
    )
    paso_temporal: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
        default=dict,
        comment="Datos temporales del flujo de autenticación (ej: cedula capturada antes de validar)",
    )
    autenticado: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
    )
    creada_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
    expira_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )
    ultimo_mensaje: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )
