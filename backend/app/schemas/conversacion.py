import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict

from app.schemas.solicitud import EmpleadoResumen


class ConversacionCreate(BaseModel):
    """Para insertar un mensaje en el historial."""

    cedula: str
    telefono_whatsapp: str
    rol: Literal["user", "bot"]
    contenido: str
    metadata_extra: dict[str, Any] | None = None


class ConversacionResponse(BaseModel):
    id: uuid.UUID
    cedula: str
    telefono_whatsapp: str
    rol: str
    contenido: str
    metadata_extra: dict[str, Any] | None
    timestamp: datetime

    model_config = ConfigDict(from_attributes=True)


class HistorialResponse(BaseModel):
    """Historial básico (compat)."""

    cedula: str
    total_mensajes: int
    mensajes: list[ConversacionResponse]


# ── Versión enriquecida para el portal ──────────────────────────────────────


class SesionResumen(BaseModel):
    """Resumen de la sesión actual del empleado (si está activa)."""

    id: uuid.UUID
    telefono_whatsapp: str
    paso: str
    autenticado: bool
    creada_en: datetime
    expira_en: datetime
    segundos_para_expirar: int


class HistorialEnriched(BaseModel):
    """Historial + datos del empleado + sesión actual + contadores."""

    cedula: str
    empleado: EmpleadoResumen | None
    sesion_actual: SesionResumen | None
    total_mensajes: int
    total_solicitudes: int
    mensajes: list[ConversacionResponse]
