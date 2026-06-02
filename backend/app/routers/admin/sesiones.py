from datetime import datetime, timedelta, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import StreamingResponse
from sqlalchemy import and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import logger
from app.core.roles import require_role
from app.db.postgres import get_db_session
from app.db.sqlserver import fetch_empleados_by_cedulas
from app.models.conversacion import Conversacion
from app.models.sesion import Sesion
from app.schemas.empleado import Empleado
from app.schemas.sesion import (
    SesionEnriched,
    SesionListEnriched,
    SesionStats,
)
from app.schemas.solicitud import EmpleadoResumen
from app.services.event_bus import (
    CHANNEL_SESIONES,
    SSE_HEADERS,
    Event,
    bus,
    stream_channel,
)
from app.services.sesion_manager import revocar_sesion

router = APIRouter(tags=["admin-sesiones"])

_POR_EXPIRAR_THRESHOLD = timedelta(minutes=5)


def _iniciales(nombre: str) -> str:
    parts = nombre.strip().split()
    if not parts:
        return "—"
    if len(parts) == 1:
        return parts[0][:2].upper()
    return (parts[0][0] + parts[1][0]).upper()


def _build_empleado_resumen(
    empleado_raw: dict | None,
) -> EmpleadoResumen | None:
    if empleado_raw is None:
        return None
    try:
        emp = Empleado.model_validate(empleado_raw)
    except Exception:
        return None
    nombre = emp.nombre_display
    sucursal_raw = empleado_raw.get("sucursal")
    return EmpleadoResumen(
        cedula=emp.cedula,
        nombre_display=nombre,
        iniciales=_iniciales(nombre),
        cargo=emp.cargo,
        departamento=emp.departamento,
        sucursal=sucursal_raw if isinstance(sucursal_raw, str) else None,
        telefono_whatsapp=emp.telefono_whatsapp,
        email=emp.email,
        fecha_ingreso=emp.fecha_ingreso,
        numero_empleado=emp.numero_empleado,
    )


async def _last_messages_by_cedula(
    db: AsyncSession, cedulas: list[str]
) -> dict[str, tuple[str, str]]:
    """Para cada cedula, retorna el último mensaje (contenido, rol).

    Usa DISTINCT ON de PostgreSQL para hacerlo en una sola query.
    """
    if not cedulas:
        return {}
    stmt = (
        select(Conversacion.cedula, Conversacion.contenido, Conversacion.rol)
        .where(Conversacion.cedula.in_(cedulas))
        .distinct(Conversacion.cedula)
        .order_by(Conversacion.cedula, Conversacion.timestamp.desc())
    )
    result = await db.execute(stmt)
    return {ced: (cont, rol) for ced, cont, rol in result.all()}


def _to_enriched(
    sesion: Sesion,
    empleado_raw: dict | None,
    last_msg: tuple[str, str] | None,
    now: datetime,
) -> SesionEnriched:
    minutos_activa = max(0, int((now - sesion.creada_en).total_seconds() / 60))
    delta_expirar = sesion.expira_en - now
    segundos_para_expirar = max(0, int(delta_expirar.total_seconds()))
    por_expirar = delta_expirar < _POR_EXPIRAR_THRESHOLD and segundos_para_expirar > 0

    preview, rol_preview = (None, None)
    if last_msg is not None:
        contenido, rol = last_msg
        preview = contenido[:140]
        rol_preview = rol

    return SesionEnriched(
        id=sesion.id,
        telefono_whatsapp=sesion.telefono_whatsapp,
        cedula=sesion.cedula,
        paso=sesion.paso,
        autenticado=sesion.autenticado,
        creada_en=sesion.creada_en,
        expira_en=sesion.expira_en,
        ultimo_mensaje=sesion.ultimo_mensaje,
        minutos_activa=minutos_activa,
        segundos_para_expirar=segundos_para_expirar,
        por_expirar=por_expirar,
        empleado=_build_empleado_resumen(empleado_raw),
        ultimo_mensaje_preview=preview,
        ultimo_mensaje_rol=rol_preview,
    )


async def _build_stats(db: AsyncSession, now: datetime) -> SesionStats:
    """Calcula las KPIs del panel de sesiones.

    Activas/por-expirar miran solo filas con terminada_en IS NULL (sesiones vivas).
    Sesiones hoy y Tiempo promedio agregan sobre TODAS las creadas hoy, incluidas
    las ya terminadas (revocadas/expiradas) — soft delete preserva el histórico.
    """
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    five_min_from_now = now + _POR_EXPIRAR_THRESHOLD

    activas = int(
        (
            await db.execute(
                select(func.count(Sesion.id)).where(Sesion.terminada_en.is_(None))
            )
        ).scalar_one()
        or 0
    )
    por_expirar = int(
        (
            await db.execute(
                select(func.count(Sesion.id)).where(
                    and_(
                        Sesion.terminada_en.is_(None),
                        Sesion.expira_en > now,
                        Sesion.expira_en <= five_min_from_now,
                    )
                )
            )
        ).scalar_one()
        or 0
    )
    # Duración real: para vivas, ultimo_mensaje - creada_en; para terminadas,
    # terminada_en - creada_en. Promediamos solo entre las creadas hoy.
    duracion_seg = func.extract(
        "epoch",
        func.coalesce(Sesion.terminada_en, Sesion.ultimo_mensaje) - Sesion.creada_en,
    )
    avg_minutes_result = await db.execute(
        select(func.coalesce(func.avg(duracion_seg / 60), 0)).where(
            Sesion.creada_en >= today_start
        )
    )
    tiempo_promedio = int(avg_minutes_result.scalar_one() or 0)
    sesiones_hoy = int(
        (
            await db.execute(
                select(func.count(Sesion.id)).where(Sesion.creada_en >= today_start)
            )
        ).scalar_one()
        or 0
    )
    return SesionStats(
        activas_ahora=activas,
        por_expirar=por_expirar,
        tiempo_promedio_minutos=tiempo_promedio,
        sesiones_hoy=sesiones_hoy,
    )


# ─── LIST ─────────────────────────────────────────────────────────────────────


@router.get("/sesiones", response_model=SesionListEnriched)
async def listar_sesiones(
    db: Annotated[AsyncSession, Depends(get_db_session)],
    _: Annotated[dict, Depends(require_role("viewer"))],
    solo_autenticadas: bool = False,
    por_expirar: bool = False,
    q: str | None = Query(None, description="Búsqueda parcial en teléfono o cédula"),
) -> SesionListEnriched:
    """Lista enriquecida de sesiones activas + stats agregados.

    Filtros:
      - solo_autenticadas: omite sesiones sin auth completada
      - por_expirar: solo sesiones a punto de expirar (< 5 min)
      - q: búsqueda parcial en telefono_whatsapp o cedula
    """
    now = datetime.now(timezone.utc)
    five_min_from_now = now + _POR_EXPIRAR_THRESHOLD

    base = (
        select(Sesion)
        .where(Sesion.terminada_en.is_(None))
        .order_by(Sesion.ultimo_mensaje.desc())
    )
    if solo_autenticadas:
        base = base.where(Sesion.autenticado.is_(True))
    if por_expirar:
        base = base.where(
            and_(Sesion.expira_en > now, Sesion.expira_en <= five_min_from_now)
        )
    if q:
        like = f"%{q.strip()}%"
        base = base.where(
            or_(Sesion.telefono_whatsapp.ilike(like), Sesion.cedula.ilike(like))
        )

    sesiones = list((await db.execute(base)).scalars().all())

    cedulas = [s.cedula for s in sesiones if s.cedula]
    empleados_map = await fetch_empleados_by_cedulas(cedulas)
    last_msgs = await _last_messages_by_cedula(db, cedulas)

    items = [
        _to_enriched(
            s,
            empleados_map.get(s.cedula) if s.cedula else None,
            last_msgs.get(s.cedula) if s.cedula else None,
            now,
        )
        for s in sesiones
    ]
    stats = await _build_stats(db, now)

    return SesionListEnriched(total=len(items), items=items, stats=stats)


# ─── REVOKE ───────────────────────────────────────────────────────────────────


@router.delete(
    "/sesiones/{telefono}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def revocar_sesion_endpoint(
    telefono: str,
    db: Annotated[AsyncSession, Depends(get_db_session)],
    _: Annotated[dict, Depends(require_role("admin"))],
) -> None:
    """Revoca la sesión de un empleado + publica evento SSE."""
    eliminada = await revocar_sesion(db, telefono)
    if not eliminada:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No existe sesión activa para el teléfono {telefono}",
        )
    logger.info(f"Sesión revocada desde portal admin | telefono={telefono}")
    await bus.publish(
        CHANNEL_SESIONES,
        Event(
            type="session.changed",
            data={"action": "revoked", "telefono_whatsapp": telefono},
        ),
    )


# ─── SSE STREAM ───────────────────────────────────────────────────────────────


@router.get("/sesiones/stream")
async def stream_sesiones(
    _: Annotated[dict, Depends(require_role("viewer"))],
) -> StreamingResponse:
    """Server-Sent Events: emite cada vez que cambia el estado de alguna sesión.

    Eventos:
      - session.changed: una sesión fue creada, renovada, autenticada o revocada
    """
    return StreamingResponse(
        stream_channel(CHANNEL_SESIONES),
        media_type="text/event-stream",
        headers=SSE_HEADERS,
    )
