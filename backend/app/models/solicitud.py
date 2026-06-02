import uuid
from datetime import datetime
from sqlalchemy import DateTime, String, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base


class Solicitud(Base):
    """Solicitud de RRHH creada por un empleado a través del chatbot."""

    __tablename__ = "solicitudes"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    numero_caso: Mapped[str | None] = mapped_column(
        String(12),
        unique=True,
        index=True,
        nullable=True,
        comment="Código de caso corto y legible para el empleado (ej. en WhatsApp)",
    )
    cedula: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        index=True,
        comment="Cédula del empleado que creó la solicitud (FK lógico a SQL Server)",
    )
    tipo: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        comment="Tipo de solicitud: vacaciones, constancia, permiso, etc.",
    )
    descripcion: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )
    estado: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="pendiente",
        index=True,
        comment="Estado: pendiente|en_proceso|completada|rechazada",
    )
    archivo_pdf_path: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True,
        comment="Ruta o URL del PDF adjunto por el admin para enviar al empleado",
    )
    creada_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
    actualizada_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )
