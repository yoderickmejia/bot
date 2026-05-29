import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class DashboardKPIs(BaseModel):
    """Indicadores cuantitativos del dashboard."""

    solicitudes_pendientes: int
    solicitudes_nuevas_hoy: int
    completadas_hoy: int
    completadas_ayer: int
    sesiones_activas_total: int
    sesiones_autenticadas: int
    total_empleados: int


class SolicitudPorTipo(BaseModel):
    """Agregación de solicitudes por tipo, separando completadas vs pendientes."""

    tipo: str
    completadas: int
    pendientes: int  # incluye estados 'pendiente' y 'en_proceso'
    total: int


class SolicitudResumen(BaseModel):
    """Resumen de una solicitud para mostrar en la lista de últimas 5."""

    id: uuid.UUID
    cedula: str
    nombre_display: str
    iniciales: str
    tipo: str
    estado: str
    minutos_atras: int
    creada_en: datetime

    model_config = ConfigDict(from_attributes=True)


class SucursalCount(BaseModel):
    """Cantidad de empleados en una sucursal."""

    nombre: str
    total: int


class DashboardResponse(BaseModel):
    """Respuesta agregada del endpoint GET /api/v1/admin/dashboard."""

    kpis: DashboardKPIs
    solicitudes_por_tipo: list[SolicitudPorTipo]
    ultimas_solicitudes: list[SolicitudResumen]
    sucursales: list[SucursalCount]
    sucursales_disponibles: bool  # False si el campo no existe en SQL Server
    generado_en: datetime
