"""Orquesta el envío de un PDF a un empleado por WhatsApp vía Twilio.

Twilio descarga el archivo desde `MediaUrl`, por lo que generamos un token
JWT corto (TTL 15 min) y armamos la URL pública
`<TWILIO_WEBHOOK_BASE_URL>/api/v1/media/<token>` que el cliente Twilio incluirá
en el request.
"""

import uuid

from app.config import settings
from app.core.logging import logger
from app.core.media_tokens import create_media_token
from app.services.whatsapp_client import send_document_by_url


async def enviar_pdf_a_empleado(
    to_phone: str,
    solicitud_id: uuid.UUID,
    caption: str | None = None,
) -> bool:
    """Genera un token corto, arma la MediaUrl pública y dispara el envío por Twilio.

    Args:
        to_phone: Teléfono del destinatario en E.164 (ej: +50688887777).
        solicitud_id: ID de la solicitud cuyo PDF se va a enviar.
        caption: Texto opcional que acompaña el documento.

    Returns:
        True si Twilio aceptó el mensaje, False si hubo error.
    """
    if not settings.twilio_webhook_base_url:
        logger.error(
            "TWILIO_WEBHOOK_BASE_URL no está configurado: imposible armar MediaUrl"
        )
        return False

    token = create_media_token(solicitud_id)
    base = settings.twilio_webhook_base_url.rstrip("/")
    media_url = f"{base}/api/v1/media/{token}"

    return await send_document_by_url(
        to_phone=to_phone,
        media_url=media_url,
        caption=caption,
    )
