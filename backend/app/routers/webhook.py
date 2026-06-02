import unicodedata
from typing import Any

from fastapi import APIRouter, Depends, Request, Response, status
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from twilio.request_validator import RequestValidator

from app.config import settings
from app.core.logging import logger
from app.db.postgres import get_db_session
from app.db.sqlserver import fetch_empleado_by_cedula
from app.models.conversacion import Conversacion
from app.prompts.sistema import build_system_prompt
from app.schemas.empleado import Empleado
from app.schemas.whatsapp import TwilioInboundMessage
from app.services.accion_executor import ejecutar_accion
from app.services.autenticacion import procesar_paso_autenticacion
from app.services.clasificador import clasificar_rapido
from app.services.menu import procesar_menu
from app.services.event_bus import (
    CHANNEL_SESIONES,
    Event,
    bus,
    channel_conversacion,
)
from app.services.ollama_client import get_accion
from app.services.sesion_manager import (
    get_or_create_sesion,
    renovar_sesion,
    revocar_sesion,
)
from app.services.whatsapp_client import (
    send_text_message,
    send_unsupported_message_response,
)

router = APIRouter(tags=["webhook"])

_SIGNATURE_HEADER = "X-Twilio-Signature"
_EMPTY_TWIML = "<?xml version='1.0' encoding='UTF-8'?><Response></Response>"

_MSG_ERROR_GENERICO = (
    "Ocurrió un error inesperado. Por favor intentá de nuevo en unos momentos."
)
_MSG_ERROR_SESION = (
    "Ocurrió un error con tu sesión. "
    "Por favor enviá cualquier mensaje para reiniciar."
)
_MSG_ERROR_DATOS = (
    "No pude obtener tus datos en este momento. "
    "Por favor intentá de nuevo o contactá a Recursos Humanos."
)
_MSG_DESPEDIDA = (
    f"¡Listo! Cerré tu sesión 👋. Gracias por usar *{settings.asistente_nombre}*.\n\n"
    "Cuando quieras, enviame cualquier mensaje y empezamos una nueva "
    "conversación desde cero."
)

# Palabras (mensaje completo) que cierran la sesión y reinician desde cero.
_PALABRAS_DESPEDIDA = frozenset(
    {"adios", "chao", "salir", "cerrar sesion", "terminar"}
)


def _es_despedida(texto: str) -> bool:
    """True si el mensaje completo es una palabra de cierre de sesión.

    Normaliza (minúsculas, sin tildes) y exige coincidencia exacta del mensaje
    entero, para no cerrar la sesión si "adiós" aparece dentro de una frase.
    """
    normalizado = unicodedata.normalize("NFKD", texto.strip().lower())
    sin_tildes = "".join(c for c in normalizado if not unicodedata.combining(c))
    return sin_tildes in _PALABRAS_DESPEDIDA


def _public_url(request: Request) -> str:
    """URL pública exacta que Twilio usó para firmar el request.

    Detrás de un proxy (ngrok/ingress) el host que ve FastAPI no es el público,
    por eso TWILIO_WEBHOOK_BASE_URL permite forzar el host correcto. Sin él se
    usa la URL del request tal cual (válido solo si no hay proxy de por medio).
    """
    if settings.twilio_webhook_base_url:
        base = settings.twilio_webhook_base_url.rstrip("/")
        return f"{base}{request.url.path}"
    return str(request.url)


def _verify_twilio_signature(url: str, params: dict[str, str], signature: str | None) -> bool:
    """Valida la firma X-Twilio-Signature usando el validador oficial de Twilio.

    Twilio firma (URL + params POST ordenados) con HMAC-SHA1 usando el Auth
    Token y lo envía en base64. RequestValidator implementa ese algoritmo.
    """
    if not signature:
        return False
    validator = RequestValidator(settings.twilio_auth_token)
    return validator.validate(url, params, signature)


@router.post("/webhook")
async def recibir_mensaje(
    request: Request,
    db: AsyncSession = Depends(get_db_session),
) -> Response:
    """Recibe y procesa mensajes entrantes de WhatsApp vía Twilio.

    Valida primero la firma X-Twilio-Signature contra el Auth Token. Sin firma
    válida → 403 (no se procesa).

    IMPORTANTE: una vez verificada la firma, retorna siempre HTTP 200 (TwiML
    vacío). Los errores internos se loguean y se notifica al usuario, pero
    nunca se propagan como errores HTTP (Twilio reintentaría el mensaje).
    """
    form = await request.form()
    params: dict[str, str] = {k: str(v) for k, v in form.items()}

    if not _verify_twilio_signature(
        _public_url(request), params, request.headers.get(_SIGNATURE_HEADER)
    ):
        logger.warning("Webhook rechazado: firma X-Twilio-Signature inválida o ausente")
        return Response(content="Invalid signature", status_code=status.HTTP_403_FORBIDDEN)

    try:
        mensaje = TwilioInboundMessage.model_validate(params)
    except ValidationError:
        # No es un mensaje entrante procesable (p. ej. callback de estado sin From).
        return Response(content=_EMPTY_TWIML, media_type="application/xml")

    telefono = mensaje.from_number

    # Ignorar mensajes que no sean texto (audio, imagen, video, etc.)
    if not mensaje.is_text:
        logger.info(f"Mensaje con media no soportado | telefono={telefono}")
        await send_unsupported_message_response(telefono)
        return Response(content=_EMPTY_TWIML, media_type="application/xml")

    texto = mensaje.text_body or ""
    if not texto.strip():
        # Body vacío: típicamente un callback de estado de entrega. Ignorar.
        return Response(content=_EMPTY_TWIML, media_type="application/xml")

    logger.info(f"Mensaje de texto recibido | telefono={telefono}")

    try:
        await _procesar_mensaje(db=db, telefono=telefono, texto=texto.strip())
    except Exception as exc:
        logger.error(
            f"Error no manejado procesando mensaje | telefono={telefono} | error={exc}",
            exc_info=True,
        )
        # Revocar sesión: el próximo mensaje del empleado arranca de cero
        # (autenticación nueva), para no quedar atascado en un estado roto.
        try:
            await revocar_sesion(db, telefono)
        except Exception as revoke_exc:
            logger.error(
                f"No se pudo revocar sesión tras error | telefono={telefono} | "
                f"error={revoke_exc}"
            )
        await send_text_message(telefono, _MSG_ERROR_GENERICO)

    return Response(content=_EMPTY_TWIML, media_type="application/xml")


async def _procesar_mensaje(db: AsyncSession, telefono: str, texto: str) -> None:
    """Orquesta el flujo completo de procesamiento de un mensaje de texto.

    Maneja tanto el flujo de autenticación (3 pasos) como el flujo
    normal con Ollama una vez autenticado.
    """
    # 0. Comando de cierre de sesión: revoca y reinicia desde cero
    if _es_despedida(texto):
        await _manejar_despedida(db, telefono)
        return

    # 1. Obtener sesión activa o crear una nueva (atomic, advisory lock por teléfono)
    sesion, nueva_sesion = await get_or_create_sesion(db, telefono)
    if nueva_sesion:
        logger.info(f"Nueva sesión creada | telefono={telefono}")

    # 2. Renovar timeout deslizante (20 min desde este mensaje)
    await renovar_sesion(db, sesion)

    # Publicar evento de cambio (created o renewed) — SSE actualiza el portal
    await bus.publish(
        CHANNEL_SESIONES,
        Event(
            type="session.changed",
            data={
                "action": "created" if nueva_sesion else "renewed",
                "telefono_whatsapp": telefono,
                "cedula": sesion.cedula,
            },
        ),
    )

    # 3. Flujo de autenticación (si no está autenticado)
    if not sesion.autenticado:
        await _manejar_flujo_autenticacion(db, sesion, telefono, texto)
        return

    # 4. Flujo normal con Ollama (empleado autenticado)
    await _manejar_flujo_ollama(db, sesion, telefono, texto)


async def _manejar_despedida(db: AsyncSession, telefono: str) -> None:
    """Cierra la sesión activa (si la hay) y envía el mensaje de despedida.

    No crea una sesión nueva: el próximo mensaje del usuario arrancará limpio
    (nueva sesión + autenticación desde cero).
    """
    revocada = await revocar_sesion(db, telefono)
    if revocada:
        await bus.publish(
            CHANNEL_SESIONES,
            Event(
                type="session.changed",
                data={"action": "ended", "telefono_whatsapp": telefono},
            ),
        )
        logger.info(f"Sesión cerrada por despedida del usuario | telefono={telefono}")

    await send_text_message(telefono, _MSG_DESPEDIDA)


async def _manejar_flujo_autenticacion(
    db: AsyncSession,
    sesion: Any,
    telefono: str,
    texto: str,
) -> None:
    """Maneja el FSM de autenticación de 3 pasos."""
    resultado = await procesar_paso_autenticacion(db, sesion, texto)

    await send_text_message(telefono, resultado.mensaje_respuesta)

    # Si acaba de autenticarse, registrar el mensaje de bienvenida en conversaciones
    if resultado.autenticado and sesion.cedula:
        await _guardar_mensaje(
            db=db,
            cedula=sesion.cedula,
            telefono=telefono,
            rol="bot",
            contenido=resultado.mensaje_respuesta,
            metadata_extra={"evento": "autenticacion_exitosa"},
        )
        logger.info(
            f"Autenticación completada | telefono={telefono} | "
            f"cedula={sesion.cedula[:4]}****"
        )


async def _manejar_flujo_ollama(
    db: AsyncSession,
    sesion: Any,
    telefono: str,
    texto: str,
) -> None:
    """Maneja el flujo principal: Ollama → accion → respuesta."""
    cedula = sesion.cedula
    if not cedula:
        logger.error(f"Sesión autenticada sin cédula | telefono={telefono}")
        await send_text_message(telefono, _MSG_ERROR_SESION)
        return

    # Guardar mensaje del usuario en historial
    await _guardar_mensaje(
        db=db, cedula=cedula, telefono=telefono, rol="user", contenido=texto
    )

    # Menú guiado: si el mensaje corresponde a una opción/submenú, se resuelve
    # de forma determinística. Si devuelve None, fue texto libre → sigue a la IA.
    respuesta_menu = await procesar_menu(db, sesion, texto)
    if respuesta_menu is not None:
        await send_text_message(telefono, respuesta_menu)
        await _guardar_mensaje(
            db=db,
            cedula=cedula,
            telefono=telefono,
            rol="bot",
            contenido=respuesta_menu,
            metadata_extra={"via": "menu", "paso": sesion.paso},
        )
        return

    # Atajo determinista: si el mensaje matchea una intención clara, evitamos
    # tanto la llamada a Ollama (lenta en CPU) como el fetch a SQL Server.
    accion = clasificar_rapido(texto)
    via = "atajo"

    if accion is not None:
        logger.info(
            f"Resuelto por atajo (sin IA) | telefono={telefono} | accion={accion.accion}"
        )
    else:
        # Camino normal con Ollama (mensaje ambiguo o libre)
        via = "ollama"

        # Obtener datos del empleado para el system prompt
        empleado_raw = await fetch_empleado_by_cedula(cedula)
        if empleado_raw is None:
            logger.error(
                f"Empleado no encontrado en SQL Server para sesión autenticada | "
                f"cedula={cedula[:4]}****"
            )
            await send_text_message(telefono, _MSG_ERROR_DATOS)
            return

        empleado = Empleado.model_validate(empleado_raw)

        # Historial de últimos 5 mensajes para Ollama
        historial = await _obtener_historial_ollama(db, cedula)

        # Llamar a Ollama
        system_prompt = build_system_prompt(empleado)
        accion = await get_accion(
            system_prompt=system_prompt,
            historial=historial,
            mensaje_usuario=texto,
            telefono_whatsapp=telefono,
        )

        logger.debug(
            f"Acción de Ollama | telefono={telefono} | "
            f"cedula={cedula[:4]}**** | accion={accion.accion}"
        )

    # Ejecutar acción y obtener respuesta
    respuesta = await ejecutar_accion(
        accion=accion,
        cedula_sesion=cedula,  # SEGURIDAD: cédula siempre de la sesión, no de Ollama
        db=db,
    )

    # Enviar respuesta al empleado
    await send_text_message(telefono, respuesta)

    # Guardar respuesta del bot en historial
    await _guardar_mensaje(
        db=db,
        cedula=cedula,
        telefono=telefono,
        rol="bot",
        contenido=respuesta,
        metadata_extra={"accion": accion.accion, "via": via},
    )


async def _guardar_mensaje(
    db: AsyncSession,
    cedula: str,
    telefono: str,
    rol: str,
    contenido: str,
    metadata_extra: dict[str, Any] | None = None,
) -> None:
    """Persiste un mensaje en la tabla conversaciones y publica evento SSE."""
    conv = Conversacion(
        cedula=cedula,
        telefono_whatsapp=telefono,
        rol=rol,
        contenido=contenido,
        metadata_extra=metadata_extra,
    )
    db.add(conv)
    await db.flush()

    # Publicar evento al canal de esta conversación para SSE en vivo
    await bus.publish(
        channel_conversacion(cedula),
        Event(
            type="message.created",
            data={
                "id": str(conv.id),
                "cedula": cedula,
                "telefono_whatsapp": telefono,
                "rol": rol,
                "contenido": contenido,
                "metadata_extra": metadata_extra,
            },
        ),
    )


async def _obtener_historial_ollama(
    db: AsyncSession, cedula: str
) -> list[dict[str, str]]:
    """Obtiene los últimos 5 mensajes del empleado en formato para Ollama /api/chat.

    Convierte rol "user"/"bot" (BD) a "user"/"assistant" (Ollama API).
    Retorna en orden cronológico (más antiguo primero).
    """
    result = await db.execute(
        select(Conversacion)
        .where(Conversacion.cedula == cedula)
        .order_by(Conversacion.timestamp.desc())
        .limit(5)
    )
    mensajes = list(reversed(result.scalars().all()))

    return [
        {
            "role": "assistant" if m.rol == "bot" else "user",
            "content": m.contenido,
        }
        for m in mensajes
    ]
