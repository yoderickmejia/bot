import uuid
from datetime import datetime
from typing import Any
from sqlalchemy import DateTime, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base


class Conversacion(Base):
    """Registro de un mensaje individual en la conversación de un empleado."""

    __tablename__ = "conversaciones"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    cedula: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        index=True,
    )
    telefono_whatsapp: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        index=True,
    )
    rol: Mapped[str] = mapped_column(
        String(10),
        nullable=False,
        comment="Origen del mensaje: 'user' (empleado) o 'bot' (RHRobot)",
    )
    contenido: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )
    metadata_extra: Mapped[dict[str, Any] | None] = mapped_column(
        JSONB,
        nullable=True,
        comment="Datos extra: accion_ollama, accion_ejecutada, duración, etc.",
    )
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        index=True,
    )
