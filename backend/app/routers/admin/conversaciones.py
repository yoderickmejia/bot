from datetime import datetime, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.roles import require_role
from app.db.postgres import get_db_session
from app.db.sqlserver import fetch_empleado_by_cedula
from app.models.conversacion import Conversacion
from app.models.sesion import Sesion
from app.models.solicitud import Solicitud
from app.schemas.conversacion import (
    ConversacionResponse,
    HistorialEnriched,
    SesionResumen,
)
from app.schemas.empleado import Empleado
from app.schemas.solicitud import EmpleadoResumen
from app.services.event_bus import (
    SSE_HEADERS,
    channel_conversacion,
    stream_channel,
)

router = APIRouter(tags=["admin-conversaciones"])


def _iniciales(nombre: str) -> str:
    parts = nombre.strip().split()
    if not parts:
        return "—"
    if len(parts) == 1:
        return parts[0][:2].upper()
    return (parts[0][0] + parts[1][0]).upper()


def _build_empleado_resumen(empleado_raw: dict | None) -> EmpleadoResumen | None:
    if empleado_raw is None:
        return None
    try:
        emp = Empleado.model_validate(empleado_raw)
    except Exception:
        return None
    nombre = emp.nombre_display
    return EmpleadoResumen(
        cedula=emp.cedula,
        nombre_display=nombre,
        iniciales=_iniciales(nombre),
        cargo=emp.cargo,
        departamento=emp.departamento,
        sucursal=empleado_raw.get("sucursal")
        if isinstance(empleado_raw.get("sucursal"), str)
        else None,
        telefono_whatsapp=emp.telefono_whatsapp,
        email=emp.email,
        fecha_ingreso=emp.fecha_ingreso,
        numero_empleado=emp.numero_empleado,
    )


@router.get("/conversaciones/{cedula}", response_model=HistorialEnriched)
async def obtener_historial(
    cedula: str,
    db: Annotated[AsyncSession, Depends(get_db_session)],
    _: Annotated[dict, Depends(require_role("viewer"))],
    limite: Annotated[int, Query(ge=1, le=500)] = 100,
) -> HistorialEnriched:
    """Historial completo + datos del empleado + sesión actual + contadores.

    Reemplaza al endpoint básico anterior: ahora retorna toda la info que el
    panel de conversaciones necesita en una sola request.
    """
    now = datetime.now(timezone.utc)

    # Mensajes (orden cronológico ASC)
    mensajes_result = await db.execute(
        select(Conversacion)
        .where(Conversacion.cedula == cedula)
        .order_by(Conversacion.timestamp.asc())
        .limit(limite)
    )
    mensajes = list(mensajes_result.scalars().all())

    # Total real (sin limit)
    total_msgs = int(
        (
            await db.execute(
                select(func.count(Conversacion.id)).where(
                    Conversacion.cedula == cedula
                )
            )
        ).scalar_one()
        or 0
    )

    # Total solicitudes
    total_sols = int(
        (
            await db.execute(
                select(func.count(Solicitud.id)).where(Solicitud.cedula == cedula)
            )
        ).scalar_one()
        or 0
    )

    # Sesión actual (si existe y no expiró)
    sesion_result = await db.execute(
        select(Sesion)
        .where(
            Sesion.cedula == cedula,
            Sesion.expira_en > now,
            Sesion.terminada_en.is_(None),
        )
        .limit(1)
    )
    sesion = sesion_result.scalar_one_or_none()
    sesion_resumen: SesionResumen | None = None
    if sesion is not None:
        segundos = max(0, int((sesion.expira_en - now).total_seconds()))
        sesion_resumen = SesionResumen(
            id=sesion.id,
            telefono_whatsapp=sesion.telefono_whatsapp,
            paso=sesion.paso,
            autenticado=sesion.autenticado,
            creada_en=sesion.creada_en,
            expira_en=sesion.expira_en,
            segundos_para_expirar=segundos,
        )

    # Empleado desde SQL Server
    empleado_raw = await fetch_empleado_by_cedula(cedula)
    empleado = _build_empleado_resumen(empleado_raw)

    return HistorialEnriched(
        cedula=cedula,
        empleado=empleado,
        sesion_actual=sesion_resumen,
        total_mensajes=total_msgs,
        total_solicitudes=total_sols,
        mensajes=[ConversacionResponse.model_validate(m) for m in mensajes],
    )


@router.get("/conversaciones/{cedula}/stream")
async def stream_conversacion(
    cedula: str,
    _: Annotated[dict, Depends(require_role("viewer"))],
) -> StreamingResponse:
    """Server-Sent Events: emite cada mensaje nuevo en la conversación de esta cédula.

    Eventos:
      - message.created: nuevo mensaje (user o bot)
    """
    return StreamingResponse(
        stream_channel(channel_conversacion(cedula)),
        media_type="text/event-stream",
        headers=SSE_HEADERS,
    )
