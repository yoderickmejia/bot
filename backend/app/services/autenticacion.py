from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import logger
from app.db.sqlserver import fetch_empleado_by_cedula
from app.models.sesion import Sesion
from app.schemas.empleado import Empleado
from app.services import mensajes
from app.services.sesion_manager import marcar_autenticado


@dataclass
class ResultadoAuth:
    """Resultado del procesamiento de un paso del FSM de autenticación."""
    mensaje_respuesta: str
    autenticado: bool = False
    empleado: Empleado | None = None


async def procesar_paso_autenticacion(
    db: AsyncSession,
    sesion: Sesion,
    mensaje_usuario: str,
) -> ResultadoAuth:
    """Procesa un mensaje dentro del FSM de autenticación (solo cédula).

    Estados:
    - saludo: responde bienvenida y pide cédula → esperando_cedula.
    - esperando_cedula: verifica la cédula contra SQL Server. Si existe, marca
      autenticado y deja la sesión en 'menu_principal' (el FSM de menú toma desde
      ahí). Si no, vuelve a pedir la cédula.

    El primer mensaje del usuario siempre desencadena el saludo porque la sesión
    arranca en paso='saludo'.
    """
    paso = sesion.paso

    logger.debug(
        f"FSM auth | telefono={sesion.telefono_whatsapp} | paso={paso} | "
        f"msg_preview={mensaje_usuario[:30]!r}"
    )

    if paso == "saludo":
        sesion.paso = "esperando_cedula"
        await db.flush()
        return ResultadoAuth(mensaje_respuesta=mensajes.BIENVENIDA)

    if paso == "esperando_cedula":
        cedula = mensaje_usuario.strip()
        if not cedula:
            return ResultadoAuth(mensaje_respuesta=mensajes.PEDIR_CEDULA)

        empleado_raw = await fetch_empleado_by_cedula(cedula)

        if empleado_raw is None:
            logger.warning(
                f"Cédula no encontrada | telefono={sesion.telefono_whatsapp} | "
                f"cedula={cedula[:4]}****"
            )
            return ResultadoAuth(mensaje_respuesta=mensajes.CREDENCIALES_INVALIDAS)

        empleado = Empleado.model_validate(empleado_raw)
        await marcar_autenticado(db, sesion, cedula)
        # El FSM de menú arranca acá: dejamos la sesión lista en el menú principal.
        sesion.paso = "menu_principal"
        await db.flush()

        return ResultadoAuth(
            mensaje_respuesta=mensajes.autenticado(empleado.nombre_display),
            autenticado=True,
            empleado=empleado,
        )

    # Paso desconocido — reset defensivo al saludo.
    logger.error(
        f"Paso de auth desconocido | paso={paso!r} | "
        f"telefono={sesion.telefono_whatsapp}"
    )
    sesion.paso = "saludo"
    sesion.paso_temporal = {}
    await db.flush()
    return ResultadoAuth(mensaje_respuesta=mensajes.BIENVENIDA)
