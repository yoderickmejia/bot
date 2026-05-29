import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict

from app.schemas.solicitud import EmpleadoResumen


class SesionBase(BaseModel):
    telefono_whatsapp: str
    cedula: str | None = None
    paso: str = "saludo"
    paso_temporal: dict[str, Any] = {}
    autenticado: bool = False


class SesionCreate(SesionBase):
    """Para crear una nueva sesión. expira_en se calcula en el servicio."""

    expira_en: datetime


class SesionResponse(BaseModel):
    """Schema básico (compat)."""

    id: uuid.UUID
    telefono_whatsapp: str
    cedula: str | None
    paso: str
    autenticado: bool
    creada_en: datetime
    expira_en: datetime
    ultimo_mensaje: datetime

    model_config = ConfigDict(from_attributes=True)


class SesionListResponse(BaseModel):
    """Lista básica (compat)."""

    total: int
    items: list[SesionResponse]


# ── Versiones enriquecidas para el portal ───────────────────────────────────


class SesionEnriched(BaseModel):
    """Sesión con datos del empleado + preview del último mensaje + métricas
    pre-computadas para el portal admin.
    """

    id: uuid.UUID
    telefono_whatsapp: str
    cedula: str | None
    paso: str
    autenticado: bool
    creada_en: datetime
    expira_en: datetime
    ultimo_mensaje: datetime
    minutos_activa: int
    segundos_para_expirar: int
    por_expirar: bool  # true si segundos_para_expirar < 5 * 60
    empleado: EmpleadoResumen | None
    ultimo_mensaje_preview: str | None
    ultimo_mensaje_rol: str | None  # 'user' | 'bot'


class SesionStats(BaseModel):
    """Métricas agregadas del panel de sesiones."""

    activas_ahora: int
    por_expirar: int
    tiempo_promedio_minutos: int
    sesiones_hoy: int


class SesionListEnriched(BaseModel):
    """Listado enriquecido + stats para los KPIs superiores."""

    total: int
    items: list[SesionEnriched]
    stats: SesionStats
