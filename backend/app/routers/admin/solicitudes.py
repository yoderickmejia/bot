import os
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import logger
from app.core.roles import require_role
from app.db.postgres import get_db_session
from app.db.sqlserver import fetch_empleado_by_cedula, fetch_empleados_by_cedulas
from app.models.conversacion import Conversacion
from app.models.solicitud import Solicitud
from app.schemas.empleado import Empleado
from app.schemas.solicitud import (
    EmpleadoResumen,
    SolicitudConEmpleado,
    SolicitudDetail,
    SolicitudListEnriched,
    SolicitudResponse,
    SolicitudUpdateEstado,
)
from app.services.pdf_service import enviar_pdf_a_empleado
from app.services.sesion_manager import revocar_sesion

router = APIRouter(tags=["admin-solicitudes"])

_PDF_DIR = Path(os.environ.get("PDF_STORAGE_PATH", "/app/pdfs"))
_ESTADOS_VALIDOS = ("pendiente", "en_proceso", "completada", "rechazada")


def _iniciales(nombre: str) -> str:
    parts = nombre.strip().split()
    if not parts:
        return "—"
    if len(parts) == 1:
        return parts[0][:2].upper()
    return (parts[0][0] + parts[1][0]).upper()


def _build_empleado_resumen(
    empleado_raw: dict | None, cedula: str
) -> EmpleadoResumen | None:
    """Construye EmpleadoResumen desde el dict crudo de SQL Server."""
    if empleado_raw is None:
        return None
    try:
        emp = Empleado.model_validate(empleado_raw)
    except Exception as exc:
        logger.warning(
            f"Empleado raw inválido | cedula={cedula[:4]}**** | error={exc}"
        )
        return None
    nombre = emp.nombre_display
    sucursal_raw = empleado_raw.get("sucursal")
    sucursal = sucursal_raw if isinstance(sucursal_raw, str) else None
    return EmpleadoResumen(
        cedula=emp.cedula,
        nombre_display=nombre,
        iniciales=_iniciales(nombre),
        cargo=emp.cargo,
        departamento=emp.departamento,
        sucursal=sucursal,
        telefono_whatsapp=emp.telefono_whatsapp,
        email=emp.email,
        fecha_ingreso=emp.fecha_ingreso,
        numero_empleado=emp.numero_empleado,
    )


def _to_con_empleado(
    sol: Solicitud,
    empleado_raw: dict | None,
    now: datetime,
) -> SolicitudConEmpleado:
    minutos = max(0, int((now - sol.creada_en).total_seconds() / 60))
    return SolicitudConEmpleado(
        id=sol.id,
        numero_caso=sol.numero_caso,
        cedula=sol.cedula,
        tipo=sol.tipo,
        descripcion=sol.descripcion,
        estado=sol.estado,
        archivo_pdf_path=sol.archivo_pdf_path,
        tiene_pdf=bool(sol.archivo_pdf_path),
        creada_en=sol.creada_en,
        actualizada_en=sol.actualizada_en,
        minutos_en_cola=minutos,
        empleado=_build_empleado_resumen(empleado_raw, sol.cedula),
    )


# ─── LIST ─────────────────────────────────────────────────────────────────────


@router.get("/solicitudes", response_model=SolicitudListEnriched)
async def listar_solicitudes(
    db: Annotated[AsyncSession, Depends(get_db_session)],
    _: Annotated[dict, Depends(require_role("viewer"))],
    estado: str | None = Query(None, description="Filtra por estado exacto"),
    cedula: str | None = Query(None, description="Filtra por cédula exacta"),
    tipo: str | None = Query(None, description="Filtra por tipo exacto"),
    q: str | None = Query(None, description="Búsqueda ILIKE en cédula o tipo"),
    limit: Annotated[int, Query(ge=1, le=200)] = 25,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> SolicitudListEnriched:
    """Lista paginada de solicitudes enriquecida con datos del empleado.

    Devuelve también `counts_por_estado` (calculado SIN aplicar el filtro de
    estado) para los chips superiores del listado, evitando una segunda request.
    """
    # Separar filtros estado-vs-no-estado para que los counts sean independientes
    non_estado_filters = []
    if cedula:
        non_estado_filters.append(Solicitud.cedula == cedula)
    if tipo:
        non_estado_filters.append(Solicitud.tipo == tipo)
    if q:
        like = f"%{q.strip()}%"
        non_estado_filters.append(
            or_(Solicitud.cedula.ilike(like), Solicitud.tipo.ilike(like))
        )

    all_filters = list(non_estado_filters)
    if estado:
        all_filters.append(Solicitud.estado == estado)

    # Total y página con TODOS los filtros aplicados
    count_query = select(func.count(Solicitud.id))
    if all_filters:
        count_query = count_query.where(*all_filters)
    total = int((await db.execute(count_query)).scalar_one() or 0)

    page_query = select(Solicitud)
    if all_filters:
        page_query = page_query.where(*all_filters)
    page_query = page_query.order_by(Solicitud.creada_en.desc()).limit(limit).offset(offset)
    solicitudes = list((await db.execute(page_query)).scalars().all())

    # Counts por estado: aplican todos los filtros MENOS el de estado
    counts_query = select(Solicitud.estado, func.count(Solicitud.id))
    if non_estado_filters:
        counts_query = counts_query.where(*non_estado_filters)
    counts_query = counts_query.group_by(Solicitud.estado)
    counts_result = await db.execute(counts_query)
    counts_por_estado: dict[str, int] = {
        est: int(cnt) for est, cnt in counts_result.all()
    }
    for est in _ESTADOS_VALIDOS:
        counts_por_estado.setdefault(est, 0)

    # Batch lookup de empleados. Si SQL Server está caído / sin acceso, mostramos
    # el listado igual (la columna de empleado quedará vacía pero el portal no rompe).
    cedulas_unicas = list({s.cedula for s in solicitudes})
    try:
        empleados_map = await fetch_empleados_by_cedulas(cedulas_unicas)
    except Exception as exc:
        logger.warning(f"Batch lookup de empleados falló | error={exc}")
        empleados_map = {}

    now = datetime.now(timezone.utc)
    items = [
        _to_con_empleado(s, empleados_map.get(s.cedula), now) for s in solicitudes
    ]

    return SolicitudListEnriched(
        total=total,
        items=items,
        counts_por_estado=counts_por_estado,
        limit=limit,
        offset=offset,
    )


# ─── DETAIL ───────────────────────────────────────────────────────────────────


@router.get("/solicitudes/{solicitud_id}", response_model=SolicitudDetail)
async def get_solicitud(
    solicitud_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db_session)],
    _: Annotated[dict, Depends(require_role("viewer"))],
) -> SolicitudDetail:
    """Detalle de una solicitud + empleado + cantidad de solicitudes anteriores."""
    result = await db.execute(select(Solicitud).where(Solicitud.id == solicitud_id))
    sol = result.scalar_one_or_none()
    if sol is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Solicitud no encontrada"
        )

    # SQL Server externo puede fallar (IP bloqueada, credenciales caducadas):
    # toleramos el error para que el detalle siga funcionando sin los datos
    # de empleado, en vez de devolver 500 al portal.
    empleado_raw = None
    try:
        empleado_raw = await fetch_empleado_by_cedula(sol.cedula)
    except Exception as exc:
        logger.warning(
            f"No se pudo consultar empleado en SQL Server | "
            f"cedula={sol.cedula[:4]}**** | error={exc}"
        )

    # El teléfono "para WhatsApp" en SQL Server suele estar vacío: lo obtenemos
    # de la última conversación del empleado por WhatsApp. Esto es lo mismo que
    # hace enviar_pdf_endpoint para resolver el destinatario.
    tel_conv = await db.execute(
        select(Conversacion.telefono_whatsapp)
        .where(Conversacion.cedula == sol.cedula)
        .order_by(Conversacion.timestamp.desc())
        .limit(1)
    )
    tel_reciente = tel_conv.scalar_one_or_none()
    if tel_reciente and empleado_raw is not None:
        tel_actual = empleado_raw.get("telefono_whatsapp")
        if not (isinstance(tel_actual, str) and tel_actual.strip()):
            empleado_raw["telefono_whatsapp"] = tel_reciente

    anteriores_result = await db.execute(
        select(func.count(Solicitud.id)).where(
            Solicitud.cedula == sol.cedula, Solicitud.id != solicitud_id
        )
    )
    solicitudes_anteriores = int(anteriores_result.scalar_one() or 0)

    now = datetime.now(timezone.utc)
    base = _to_con_empleado(sol, empleado_raw, now)
    return SolicitudDetail(
        **base.model_dump(),
        solicitudes_anteriores=solicitudes_anteriores,
    )


# ─── UPDATE ESTADO ────────────────────────────────────────────────────────────


@router.put("/solicitudes/{solicitud_id}/estado", response_model=SolicitudResponse)
async def actualizar_estado(
    solicitud_id: uuid.UUID,
    body: SolicitudUpdateEstado,
    db: Annotated[AsyncSession, Depends(get_db_session)],
    _: Annotated[dict, Depends(require_role("admin"))],
) -> SolicitudResponse:
    """Cambia el estado de una solicitud. Requiere rol admin."""
    result = await db.execute(select(Solicitud).where(Solicitud.id == solicitud_id))
    sol = result.scalar_one_or_none()
    if sol is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Solicitud no encontrada"
        )

    sol.estado = body.estado
    await db.flush()
    await db.refresh(sol)
    logger.info(
        f"Estado actualizado | solicitud_id={solicitud_id} | estado={body.estado}"
    )
    return SolicitudResponse.model_validate(sol)


# ─── PDF UPLOAD / DOWNLOAD / DELETE / SEND ────────────────────────────────────


@router.post("/solicitudes/{solicitud_id}/pdf", response_model=SolicitudResponse)
async def subir_pdf(
    solicitud_id: uuid.UUID,
    archivo: Annotated[UploadFile, File(description="Archivo PDF a adjuntar")],
    db: Annotated[AsyncSession, Depends(get_db_session)],
    _: Annotated[dict, Depends(require_role("admin"))],
) -> SolicitudResponse:
    """Adjunta un PDF (o lo reemplaza si ya había uno). Admin only."""
    if archivo.content_type != "application/pdf":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El archivo debe ser un PDF (application/pdf)",
        )

    result = await db.execute(select(Solicitud).where(Solicitud.id == solicitud_id))
    sol = result.scalar_one_or_none()
    if sol is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Solicitud no encontrada"
        )

    destino_dir = _PDF_DIR / str(solicitud_id)
    destino_dir.mkdir(parents=True, exist_ok=True)
    filename = archivo.filename or f"{solicitud_id}.pdf"
    destino = destino_dir / filename
    contenido = await archivo.read()
    destino.write_bytes(contenido)

    sol.archivo_pdf_path = str(destino)
    await db.flush()
    await db.refresh(sol)
    logger.info(f"PDF adjuntado | solicitud_id={solicitud_id} | path={destino}")
    return SolicitudResponse.model_validate(sol)


@router.delete(
    "/solicitudes/{solicitud_id}/pdf", status_code=status.HTTP_204_NO_CONTENT
)
async def eliminar_pdf(
    solicitud_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db_session)],
    _: Annotated[dict, Depends(require_role("admin"))],
) -> None:
    """Elimina el PDF adjunto (archivo del disco + ruta en BD). Admin only."""
    result = await db.execute(select(Solicitud).where(Solicitud.id == solicitud_id))
    sol = result.scalar_one_or_none()
    if sol is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Solicitud no encontrada"
        )

    if sol.archivo_pdf_path:
        path = Path(sol.archivo_pdf_path)
        if path.exists():
            try:
                path.unlink()
            except OSError as exc:
                logger.warning(
                    f"No se pudo eliminar PDF del disco | path={path} | error={exc}"
                )
        sol.archivo_pdf_path = None
        await db.flush()
        logger.info(f"PDF eliminado | solicitud_id={solicitud_id}")


@router.get("/solicitudes/{solicitud_id}/pdf")
async def descargar_pdf(
    solicitud_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db_session)],
    _: Annotated[dict, Depends(require_role("viewer"))],
) -> FileResponse:
    """Sirve el PDF adjunto. Usado por el frontend para preview en iframe."""
    result = await db.execute(select(Solicitud).where(Solicitud.id == solicitud_id))
    sol = result.scalar_one_or_none()
    if sol is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Solicitud no encontrada"
        )
    if not sol.archivo_pdf_path:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Esta solicitud no tiene PDF adjunto",
        )
    path = Path(sol.archivo_pdf_path)
    if not path.exists():
        raise HTTPException(
            status_code=status.HTTP_410_GONE,
            detail="El archivo PDF ya no está en el servidor (path obsoleto)",
        )
    return FileResponse(
        path,
        media_type="application/pdf",
        filename=path.name,
        headers={"Content-Disposition": f'inline; filename="{path.name}"'},
    )


@router.post(
    "/solicitudes/{solicitud_id}/enviar-pdf",
    status_code=status.HTTP_200_OK,
)
async def enviar_pdf_endpoint(
    solicitud_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db_session)],
    _: Annotated[dict, Depends(require_role("admin"))],
) -> dict[str, str]:
    """Envía el PDF al empleado por WhatsApp y marca la solicitud como completada."""
    result = await db.execute(select(Solicitud).where(Solicitud.id == solicitud_id))
    sol = result.scalar_one_or_none()
    if sol is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Solicitud no encontrada"
        )
    if not sol.archivo_pdf_path:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="La solicitud no tiene un PDF adjunto. Subí el PDF primero.",
        )

    # Buscar teléfono más reciente en conversaciones
    tel_result = await db.execute(
        select(Conversacion.telefono_whatsapp)
        .where(Conversacion.cedula == sol.cedula)
        .order_by(Conversacion.timestamp.desc())
        .limit(1)
    )
    telefono = tel_result.scalar_one_or_none()

    # Fallback: campo telefono_whatsapp en SQL Server (puede fallar si SQL está caído).
    if not telefono:
        try:
            empleado_raw = await fetch_empleado_by_cedula(sol.cedula)
        except Exception as exc:
            logger.warning(
                f"Fallback SQL Server falló al enviar PDF | "
                f"cedula={sol.cedula[:4]}**** | error={exc}"
            )
            empleado_raw = None
        if empleado_raw:
            tel_sql = empleado_raw.get("telefono_whatsapp")
            if isinstance(tel_sql, str) and tel_sql.strip():
                telefono = tel_sql.strip()

    if not telefono:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=(
                "No se encontró el número de WhatsApp del empleado. "
                "El empleado debe haber enviado al menos un mensaje por WhatsApp."
            ),
        )

    enviado = await enviar_pdf_a_empleado(
        to_phone=telefono,
        solicitud_id=sol.id,
        caption=f"Respuesta a tu solicitud de {sol.tipo}",
    )
    if not enviado:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="No se pudo enviar el PDF por WhatsApp. Revisar logs del backend.",
        )

    sol.estado = "completada"
    await db.flush()

    # Revocar la sesión: el empleado debe re-autenticarse en su próximo mensaje
    # (cierre del ciclo después de que RRHH entrega el documento).
    await revocar_sesion(db, telefono)

    logger.info(
        f"PDF enviado y solicitud completada | solicitud_id={solicitud_id} | "
        f"cedula={sol.cedula[:4]}**** | telefono={telefono}"
    )
    return {"mensaje": "PDF enviado exitosamente al empleado"}
