import uuid
from datetime import date
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import logger
from app.db.sqlserver import fetch_empleado_by_cedula
from app.models.solicitud import Solicitud
from app.schemas.empleado import Empleado
from app.schemas.ollama import (
    AccionAyuda,
    AccionConsultarBD,
    AccionConsultarSolicitudes,
    AccionCrearSolicitud,
    AccionOllama,
    AccionPedirDatos,
    AccionResponder,
)

_MSG_AYUDA = (
    "Puedo ayudarte con lo siguiente:\n\n"
    "• *Consultar tus datos*: cargo, departamento, fecha de ingreso, email\n"
    "• *Crear solicitudes*: vacaciones, permisos, constancias laborales, certificados\n"
    "• *Ver tus solicitudes*: estado de trámites en curso\n\n"
    "Describí lo que necesitás con tus propias palabras."
)

# Mapeo: campo solicitado por Ollama → (atributo en Empleado, etiqueta para el usuario)
_CAMPOS_BD: dict[str, tuple[str, str]] = {
    "cargo": ("cargo", "tu cargo"),
    "departamento": ("departamento", "tu departamento"),
    "fecha_ingreso": ("fecha_ingreso", "tu fecha de ingreso"),
    "email": ("email", "tu email corporativo"),
    "numero_empleado": ("numero_empleado", "tu número de empleado"),
}


async def ejecutar_accion(
    accion: AccionOllama,
    cedula_sesion: str,
    db: AsyncSession,
) -> str:
    """Ejecuta la acción validada de Ollama y retorna el texto de respuesta al empleado.

    SEGURIDAD: cedula_sesion siempre proviene de la sesión autenticada en PostgreSQL.
    Nunca usar cédulas que vengan del payload de Ollama (riesgo de prompt injection).

    Args:
        accion: AccionOllama ya validada con Pydantic.
        cedula_sesion: Cédula del empleado autenticado (de la sesión, no de Ollama).
        db: AsyncSession de PostgreSQL para operaciones de escritura/lectura.

    Returns:
        Texto que se enviará al empleado por WhatsApp.
    """
    match accion:
        case AccionResponder():
            return accion.datos.mensaje

        case AccionConsultarBD():
            return await _consultar_bd(accion.datos.campo, cedula_sesion)

        case AccionCrearSolicitud():
            return await _crear_solicitud(
                db=db,
                cedula=cedula_sesion,
                tipo=accion.datos.tipo,
                descripcion=accion.datos.descripcion,
            )

        case AccionConsultarSolicitudes():
            return await _consultar_solicitudes(db=db, cedula=cedula_sesion)

        case AccionPedirDatos():
            return accion.datos.pregunta

        case AccionAyuda():
            return _MSG_AYUDA

    # Fallback defensivo (no debería llegar acá si AccionOllama está bien definida)
    logger.error(f"Acción no reconocida en executor | tipo={type(accion).__name__}")
    return "Ocurrió un error procesando tu solicitud. Por favor intentá de nuevo."


async def _consultar_bd(campo: str, cedula: str) -> str:
    """Consulta un campo del empleado en SQL Server.

    SEGURIDAD: siempre filtra por la cédula de la sesión autenticada.
    Solo expone campos del mapeo _CAMPOS_BD; ignora cualquier campo no listado.
    """
    campo_norm = campo.lower().strip()

    if campo_norm not in _CAMPOS_BD:
        campos_validos = ", ".join(_CAMPOS_BD.keys())
        logger.warning(f"Campo no permitido solicitado por Ollama | campo={campo!r}")
        return (
            f"No puedo consultar ese dato. "
            f"Los campos disponibles son: {campos_validos}."
        )

    empleado_raw = await fetch_empleado_by_cedula(cedula)
    if empleado_raw is None:
        logger.error(f"Empleado no encontrado en SQL Server | cedula={cedula[:4]}****")
        return "No pude obtener tus datos. Por favor contactá a RRHH directamente."

    empleado = Empleado.model_validate(empleado_raw)
    attr_name, etiqueta = _CAMPOS_BD[campo_norm]
    valor = getattr(empleado, attr_name, None)

    if valor is None:
        return f"No tengo ese dato disponible en tu perfil ({etiqueta})."

    # Formatear fecha si corresponde
    if isinstance(valor, date):
        valor = valor.strftime("%d/%m/%Y")

    logger.debug(
        f"Campo consultado | cedula={cedula[:4]}**** | campo={campo_norm}"
    )
    return f"*{etiqueta.capitalize()}*: {valor}"


async def _crear_solicitud(
    db: AsyncSession,
    cedula: str,
    tipo: str,
    descripcion: str | None,
) -> str:
    """Crea una solicitud de RRHH en PostgreSQL.

    SEGURIDAD: siempre usa la cédula de la sesión autenticada.
    """
    solicitud = Solicitud(
        cedula=cedula,
        tipo=tipo,
        descripcion=descripcion,
    )
    db.add(solicitud)
    await db.flush()

    logger.info(
        f"Solicitud creada | cedula={cedula[:4]}**** | tipo={tipo} | id={solicitud.id}"
    )
    return (
        f"Tu solicitud de *{tipo}* fue registrada exitosamente.\n"
        f"Número de solicitud: `{solicitud.id}`\n\n"
        "El equipo de RRHH la revisará a la brevedad."
    )


async def _consultar_solicitudes(db: AsyncSession, cedula: str) -> str:
    """Lista las últimas solicitudes del empleado.

    SEGURIDAD: siempre filtra por la cédula de la sesión autenticada.
    """
    result = await db.execute(
        select(Solicitud)
        .where(Solicitud.cedula == cedula)
        .order_by(Solicitud.creada_en.desc())
        .limit(5)
    )
    solicitudes = result.scalars().all()

    if not solicitudes:
        return "No tenés solicitudes registradas todavía."

    lineas = ["*Tus últimas solicitudes:*"]
    for sol in solicitudes:
        fecha = sol.creada_en.strftime("%d/%m/%Y")
        lineas.append(f"• {sol.tipo} — _{sol.estado}_ ({fecha})")

    return "\n".join(lineas)
