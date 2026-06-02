import asyncio
from datetime import datetime, timedelta, timezone
from typing import Annotated, Any

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import logger
from app.core.roles import require_role
from app.db.postgres import get_db_session
from app.db.sqlserver import (
    count_empleados_by_sucursal,
    count_empleados_total,
    fetch_empleado_by_cedula,
)
from app.models.sesion import Sesion
from app.models.solicitud import Solicitud
from app.schemas.dashboard import (
    DashboardKPIs,
    DashboardResponse,
    SolicitudPorTipo,
    SolicitudResumen,
    SucursalCount,
)
from app.schemas.empleado import Empleado

router = APIRouter(tags=["admin-dashboard"])


def _iniciales(nombre: str) -> str:
    """Iniciales de 1-2 letras para mostrar en avatares."""
    parts = nombre.strip().split()
    if not parts:
        return "—"
    if len(parts) == 1:
        return parts[0][:2].upper()
    return (parts[0][0] + parts[1][0]).upper()


async def _scalar_count(db: AsyncSession, stmt) -> int:
    """Ejecuta un `select(func.count(...))` y retorna el entero (0 si vacío)."""
    result = await db.execute(stmt)
    return int(result.scalar_one() or 0)


async def _build_kpis(
    db: AsyncSession,
    today_start: datetime,
    yesterday_start: datetime,
    total_empleados: int,
) -> DashboardKPIs:
    """Calcula todos los KPIs cuantitativos."""
    solicitudes_pendientes = await _scalar_count(
        db,
        select(func.count(Solicitud.id)).where(Solicitud.estado == "pendiente"),
    )
    solicitudes_nuevas_hoy = await _scalar_count(
        db,
        select(func.count(Solicitud.id)).where(Solicitud.creada_en >= today_start),
    )
    completadas_hoy = await _scalar_count(
        db,
        select(func.count(Solicitud.id)).where(
            Solicitud.estado == "completada",
            Solicitud.actualizada_en >= today_start,
        ),
    )
    completadas_ayer = await _scalar_count(
        db,
        select(func.count(Solicitud.id)).where(
            Solicitud.estado == "completada",
            Solicitud.actualizada_en >= yesterday_start,
            Solicitud.actualizada_en < today_start,
        ),
    )
    sesiones_total = await _scalar_count(
        db, select(func.count(Sesion.id)).where(Sesion.terminada_en.is_(None))
    )
    sesiones_autenticadas = await _scalar_count(
        db,
        select(func.count(Sesion.id)).where(
            Sesion.autenticado.is_(True), Sesion.terminada_en.is_(None)
        ),
    )

    return DashboardKPIs(
        solicitudes_pendientes=solicitudes_pendientes,
        solicitudes_nuevas_hoy=solicitudes_nuevas_hoy,
        completadas_hoy=completadas_hoy,
        completadas_ayer=completadas_ayer,
        sesiones_activas_total=sesiones_total,
        sesiones_autenticadas=sesiones_autenticadas,
        total_empleados=total_empleados,
    )


async def _solicitudes_por_tipo(db: AsyncSession) -> list[SolicitudPorTipo]:
    """Agrupa solicitudes por tipo y estado. Devuelve top 6 por total."""
    result = await db.execute(
        select(Solicitud.tipo, Solicitud.estado, func.count(Solicitud.id)).group_by(
            Solicitud.tipo, Solicitud.estado
        )
    )
    # Pivot: dict[tipo, dict[estado, count]]
    stats: dict[str, dict[str, int]] = {}
    for tipo, estado, count in result.all():
        stats.setdefault(tipo, {})[estado] = int(count)

    items = [
        SolicitudPorTipo(
            tipo=tipo,
            completadas=s.get("completada", 0),
            pendientes=s.get("pendiente", 0) + s.get("en_proceso", 0),
            total=sum(s.values()),
        )
        for tipo, s in stats.items()
    ]
    items.sort(key=lambda x: x.total, reverse=True)
    return items[:6]


async def _ultimas_solicitudes(
    db: AsyncSession, now: datetime
) -> list[SolicitudResumen]:
    """Últimas 5 solicitudes con datos del empleado (consultado en paralelo a SQL Server)."""
    result = await db.execute(
        select(Solicitud).order_by(Solicitud.creada_en.desc()).limit(5)
    )
    solicitudes = list(result.scalars().all())
    if not solicitudes:
        return []

    # Fetch empleados en paralelo (cada uno usa to_thread → corren concurrente)
    empleados_data = await asyncio.gather(
        *(fetch_empleado_by_cedula(s.cedula) for s in solicitudes),
        return_exceptions=True,
    )

    resumenes: list[SolicitudResumen] = []
    for sol, emp_raw in zip(solicitudes, empleados_data, strict=True):
        if isinstance(emp_raw, BaseException):
            logger.warning(
                f"Error consultando empleado para solicitud {sol.id}: {emp_raw}"
            )
            nombre = f"Cédula {sol.cedula}"
        elif emp_raw is None:
            nombre = f"Cédula {sol.cedula}"
        else:
            try:
                nombre = Empleado.model_validate(emp_raw).nombre_display
            except Exception:
                nombre = f"Cédula {sol.cedula}"

        minutos = max(0, int((now - sol.creada_en).total_seconds() / 60))
        resumenes.append(
            SolicitudResumen(
                id=sol.id,
                cedula=sol.cedula,
                nombre_display=nombre,
                iniciales=_iniciales(nombre),
                tipo=sol.tipo,
                estado=sol.estado,
                minutos_atras=minutos,
                creada_en=sol.creada_en,
            )
        )
    return resumenes


@router.get("/dashboard", response_model=DashboardResponse)
async def get_dashboard(
    db: Annotated[AsyncSession, Depends(get_db_session)],
    _: Annotated[dict[str, Any], Depends(require_role("viewer"))],
) -> DashboardResponse:
    """Métricas agregadas para el dashboard del portal admin.

    Estructura de la respuesta:
      - kpis: contadores de pendientes, completadas, sesiones, empleados
      - solicitudes_por_tipo: top 6 tipos con desglose completadas/pendientes
      - ultimas_solicitudes: 5 más recientes con nombre del empleado resuelto
      - sucursales: top sucursales si el campo existe en SQL Server
      - sucursales_disponibles: false si el campo `sucursal` no existe

    Las queries a SQL Server (total empleados + sucursales) se ejecutan en
    paralelo vía asyncio.gather. Si SQL Server falla, los valores degradan
    a 0/[] y se loguea warning, sin romper el dashboard completo.
    """
    now = datetime.now(timezone.utc)
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    yesterday_start = today_start - timedelta(days=1)

    # SQL Server en paralelo
    total_empleados, sucursales_raw = await asyncio.gather(
        count_empleados_total(),
        count_empleados_by_sucursal(),
    )

    # PostgreSQL secuencial (misma AsyncSession comparte conexión)
    kpis = await _build_kpis(db, today_start, yesterday_start, total_empleados)
    por_tipo = await _solicitudes_por_tipo(db)
    ultimas = await _ultimas_solicitudes(db, now)

    sucursales_disponibles = sucursales_raw is not None
    sucursales: list[SucursalCount] = (
        [SucursalCount(nombre=nombre, total=total) for nombre, total in sucursales_raw]
        if sucursales_raw is not None
        else []
    )

    return DashboardResponse(
        kpis=kpis,
        solicitudes_por_tipo=por_tipo,
        ultimas_solicitudes=ultimas,
        sucursales=sucursales,
        sucursales_disponibles=sucursales_disponibles,
        generado_en=now,
    )
