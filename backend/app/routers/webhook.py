from typing import Any

from fastapi import APIRouter, Depends, Request
from fastapi.responses import PlainTextResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.core.logging import logger
from app.db.postgres import get_db_session
from app.db.sqlserver import fetch_empleado_by_cedula
from app.models.conversacion import Conversacion
from app.prompts.sistema import build_system_prompt
from app.schemas.empleado import Empleado
from app.schemas.whatsapp import WhatsAppWebhookPayload
from app.services.accion_executor import ejecutar_accion
from app.services.autenticacion import procesar_paso_autenticacion
from app.services.event_bus import (
    CHANNEL_SESIONES,
    Event,
    bus,
    channel_conversacion,
)
from app.services.ollama_client import get_accion
from app.services.sesion_manager import crear_sesion, get_sesion_activa, renovar_sesion
from app.services.whatsapp_client import (
    send_text_message,
    send_unsupported_message_response,
)

router = APIRouter(tags=["webhook"])

_MSG_ERROR_GENERICO = (
    "Ocurrió un error inesperado. Por favor intentá de nuevo en unos momentos."
)
_MSG_ERROR_SESION = (
    "Ocurrió un error con tu sesión. "
    "Por favor enviá cualquier mensaje para reiniciar."
)
_MSG_ERROR_DATOS = (
    "No pude obtener tus datos en este momento. "
    "Por favor intentá de nuevo o contactá a RRHH."
)


@router.get("/webhook")
async def verificar_webhook(request: Request) -> PlainTextResponse:
    """Verificación del webhook de Meta Cloud API (handshake inicial).

    Meta envía GET con hub.mode=subscribe, hub.challenge y hub.verify_token.
    Si el token coincide, devolvemos hub.challenge para confirmar el webhook.
    """
    params = request.query_params
    mode = params.get("hub.mode")
    challenge = params.get("hub.challenge", "")
    verify_token = params.get("hub.verify_token")

    if mode == "subscribe" and verify_token == settings.whatsapp_verify_token:
        logger.info("Webhook de WhatsApp verificado correctamente")
        return PlainTextResponse(content=challenge)

    logger.warning(
        f"Intento de verificación de webhook inválido | "
        f"mode={mode} | token_ok={verify_token == settings.whatsapp_verify_token}"
    )
    return PlainTextResponse(content="Forbidden", status_code=403)


@router.post("/webhook")
async def recibir_mensaje(
    payload: WhatsAppWebhookPayload,
    db: AsyncSession = Depends(get_db_session),
) -> dict[str, str]:
    """Recibe y procesa mensajes entrantes de WhatsApp.

    IMPORTANTE: Siempre retorna HTTP 200. Los errores internos se loguean
    y se notifica al usuario, pero nunca se propagan como errores HTTP
    (Meta reintentaría el mensaje si recibe un error).
    """
    # Ignorar payloads vacíos o sin mensajes (status updates, etc.)
    mensaje = payload.get_first_message()
    if mensaje is None:
        return {"status": "ok"}

    telefono = mensaje.from_number

    # Ignorar mensajes que no sean texto (audio, imagen, video, sticker, etc.)
    if not mensaje.is_text:
        logger.info(f"Tipo de mensaje no soportado | telefono={telefono} | tipo={mensaje.type}")
        await send_unsupported_message_response(telefono)
        return {"status": "ok"}

    texto = mensaje.text_body or ""
    if not texto.strip():
        return {"status": "ok"}

    logger.info(f"Mensaje de texto recibido | telefono={telefono}")

    try:
        await _procesar_mensaje(db=db, telefono=telefono, texto=texto.strip())
    except Exception as exc:
        logger.error(
            f"Error no manejado procesando mensaje | telefono={telefono} | error={exc}",
            exc_info=True,
        )
        await send_text_message(telefono, _MSG_ERROR_GENERICO)

    return {"status": "ok"}


async def _procesar_mensaje(db: AsyncSession, telefono: str, texto: str) -> None:
    """Orquesta el flujo completo de procesamiento de un mensaje de texto.

    Maneja tanto el flujo de autenticación (3 pasos) como el flujo
    normal con Ollama una vez autenticado.
    """
    # 1. Obtener sesión activa o crear una nueva
    sesion = await get_sesion_activa(db, telefono)
    nueva_sesion = False
    if sesion is None:
        sesion = await crear_sesion(db, telefono)
        nueva_sesion = True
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
        metadata_extra={"accion_ollama": accion.accion},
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
