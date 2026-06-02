import uuid
from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict

EstadoSolicitud = Literal["pendiente", "en_proceso", "completada", "rechazada"]


class SolicitudCreate(BaseModel):
    """Registro creado por el bot (reclamo de nómina o llamada agendada)."""

    cedula: str
    tipo: str
    descripcion: str | None = None


class SolicitudUpdateEstado(BaseModel):
    """Para que el admin cambie el estado de una solicitud."""

    estado: EstadoSolicitud


class SolicitudUpdatePdf(BaseModel):
    """Para que el admin adjunte la ruta del PDF antes de enviarlo."""

    archivo_pdf_path: str


class SolicitudResponse(BaseModel):
    """Schema básico (sin datos del empleado)."""

    id: uuid.UUID
    cedula: str
    tipo: str
    descripcion: str | None
    estado: str
    archivo_pdf_path: str | None
    creada_en: datetime
    actualizada_en: datetime

    model_config = ConfigDict(from_attributes=True)


class SolicitudListResponse(BaseModel):
    """Lista básica (mantenida por compatibilidad)."""

    total: int
    items: list[SolicitudResponse]


# ── Versiones enriquecidas con datos del empleado ───────────────────────────


class EmpleadoResumen(BaseModel):
    """Datos del empleado embebidos en respuestas de solicitudes."""

    cedula: str
    nombre_display: str
    iniciales: str
    cargo: str | None = None
    departamento: str | None = None
    sucursal: str | None = None
    telefono_whatsapp: str | None = None
    email: str | None = None
    fecha_ingreso: date | None = None
    numero_empleado: str | None = None


class SolicitudConEmpleado(BaseModel):
    """Solicitud enriquecida con datos del empleado (puede ser null si no se encontró)."""

    id: uuid.UUID
    numero_caso: str | None = None
    cedula: str
    tipo: str
    descripcion: str | None
    estado: str
    archivo_pdf_path: str | None
    tiene_pdf: bool
    creada_en: datetime
    actualizada_en: datetime
    minutos_en_cola: int
    empleado: EmpleadoResumen | None


class SolicitudListEnriched(BaseModel):
    """Listado paginado + conteos por estado para los chips de filtro."""

    total: int
    items: list[SolicitudConEmpleado]
    counts_por_estado: dict[str, int]
    limit: int
    offset: int


class SolicitudDetail(SolicitudConEmpleado):
    """Detalle: incluye cantidad de solicitudes previas del mismo empleado."""

    solicitudes_anteriores: int
