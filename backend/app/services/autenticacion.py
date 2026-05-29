from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import logger
from app.db.sqlserver import fetch_empleado_by_cedula_and_numero
from app.models.sesion import Sesion
from app.schemas.empleado import Empleado
from app.services.sesion_manager import marcar_autenticado

_MSG_BIENVENIDA = (
    "¡Hola! Soy RHRobot, tu asistente de Recursos Humanos.\n\n"
    "Para poder ayudarte, primero necesito verificar tu identidad.\n"
    "Por favor, ingresá tu número de cédula:"
)

_MSG_PEDIR_NUMERO = (
    "Gracias. Ahora ingresá tu número de empleado:"
)

_MSG_CREDENCIALES_INVALIDAS = (
    "No pude verificar tus credenciales. Verificá que la cédula "
    "y el número de empleado sean correctos.\n\n"
    "Ingresá nuevamente tu número de cédula:"
)

_MSG_AUTENTICADO = (
    "Identidad verificada. Bienvenido/a, {nombre}.\n\n"
    "¿En qué puedo ayudarte hoy? Podés preguntarme sobre:\n"
    "• Tus datos laborales (cargo, departamento, etc.)\n"
    "• Crear solicitudes (vacaciones, permisos, constancias)\n"
    "• Consultar el estado de tus solicitudes\n"
    "• Escribí *ayuda* para ver todas las opciones"
)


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
    """Procesa un mensaje dentro del FSM de autenticación en 3 pasos.

    Estados del FSM:
    - saludo: responde con bienvenida y pide cédula → transiciona a esperando_cedula
    - esperando_cedula: guarda cédula en paso_temporal → transiciona a esperando_numero
    - esperando_numero: verifica cédula+número en SQL Server → si OK, marca autenticado

    El primer mensaje del usuario (cualquiera que sea) siempre desencadena
    el saludo inicial porque la sesión arranca en paso='saludo'.

    Args:
        db: AsyncSession de PostgreSQL (sin commit — lo maneja get_db_session).
        sesion: Sesión activa del usuario en el paso actual del FSM.
        mensaje_usuario: Texto que envió el empleado.

    Returns:
        ResultadoAuth con el mensaje a devolver al empleado y el resultado de la auth.
    """
    paso = sesion.paso

    logger.debug(
        f"FSM auth | telefono={sesion.telefono_whatsapp} | paso={paso} | "
        f"msg_preview={mensaje_usuario[:30]!r}"
    )

    if paso == "saludo":
        sesion.paso = "esperando_cedula"
        await db.flush()
        return ResultadoAuth(mensaje_respuesta=_MSG_BIENVENIDA)

    if paso == "esperando_cedula":
        cedula = mensaje_usuario.strip()
        if not cedula:
            return ResultadoAuth(
                mensaje_respuesta="Por favor ingresá tu número de cédula:"
            )
        sesion.paso_temporal = {"cedula": cedula}
        sesion.paso = "esperando_numero"
        await db.flush()
        return ResultadoAuth(mensaje_respuesta=_MSG_PEDIR_NUMERO)

    if paso == "esperando_numero":
        numero_empleado = mensaje_usuario.strip()
        cedula = sesion.paso_temporal.get("cedula", "")

        if not cedula or not numero_empleado:
            sesion.paso = "esperando_cedula"
            sesion.paso_temporal = {}
            await db.flush()
            return ResultadoAuth(mensaje_respuesta=_MSG_CREDENCIALES_INVALIDAS)

        empleado_raw = await fetch_empleado_by_cedula_and_numero(cedula, numero_empleado)

        if empleado_raw is None:
            logger.warning(
                f"Credenciales incorrectas | telefono={sesion.telefono_whatsapp} | "
                f"cedula={cedula[:4]}****"
            )
            # Reinicia desde cédula (no desde saludo) para mejor UX
            sesion.paso = "esperando_cedula"
            sesion.paso_temporal = {}
            await db.flush()
            return ResultadoAuth(mensaje_respuesta=_MSG_CREDENCIALES_INVALIDAS)

        empleado = Empleado.model_validate(empleado_raw)
        await marcar_autenticado(db, sesion, cedula)

        return ResultadoAuth(
            mensaje_respuesta=_MSG_AUTENTICADO.format(nombre=empleado.nombre_display),
            autenticado=True,
            empleado=empleado,
        )

    # Paso desconocido — reset defensivo
    logger.error(
        f"Paso de auth desconocido | paso={paso!r} | "
        f"telefono={sesion.telefono_whatsapp}"
    )
    sesion.paso = "saludo"
    sesion.paso_temporal = {}
    await db.flush()
    return ResultadoAuth(mensaje_respuesta=_MSG_BIENVENIDA)
