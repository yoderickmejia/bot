import httpx
from app.config import settings
from app.core.logging import logger

_TWILIO_API_BASE = "https://api.twilio.com/2010-04-01"
_TIPO_NO_SOPORTADO_MSG = (
    "Solo puedo procesar mensajes de texto. "
    "Por favor escribí tu consulta como texto."
)


def _messages_url() -> str:
    """URL del endpoint de mensajes de Twilio para esta cuenta."""
    return f"{_TWILIO_API_BASE}/Accounts/{settings.twilio_account_sid}/Messages.json"


def _auth() -> tuple[str, str]:
    """Credenciales de Basic Auth para la API de Twilio."""
    return (settings.twilio_account_sid, settings.twilio_auth_token)


def _to_whatsapp_address(phone: str) -> str:
    """Normaliza un teléfono al formato 'whatsapp:+<E164>' que exige Twilio.

    Acepta números ya prefijados, con o sin '+'. El teléfono que persistimos
    desde el webhook viene en formato E.164 con '+' (ej: +50688887777).
    """
    phone = phone.strip()
    if phone.startswith("whatsapp:"):
        return phone
    if not phone.startswith("+"):
        phone = f"+{phone}"
    return f"whatsapp:{phone}"


async def send_text_message(
    to_phone: str,
    message: str,
    *,
    timeout: float = 15.0,
) -> bool:
    """Envía un mensaje de texto a un número de WhatsApp vía Twilio.

    Args:
        to_phone: Teléfono del destinatario (E.164, ej: +50688887777).
        message: Texto a enviar (máx. 1600 caracteres por mensaje en Twilio).
        timeout: Timeout en segundos para la llamada HTTP.

    Returns:
        True si el mensaje se aceptó correctamente, False si hubo error.
    """
    data = {
        "From": settings.twilio_whatsapp_from,
        "To": _to_whatsapp_address(to_phone),
        "Body": message,
    }

    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.post(_messages_url(), data=data, auth=_auth())
            response.raise_for_status()
            sid = response.json().get("sid", "")
            logger.info(
                f"Mensaje enviado vía Twilio | to={to_phone} | "
                f"chars={len(message)} | sid={sid}"
            )
            return True
    except httpx.HTTPStatusError as exc:
        logger.error(
            f"Error HTTP al enviar texto (Twilio) | to={to_phone} | "
            f"status={exc.response.status_code} | body={exc.response.text[:300]}"
        )
        return False
    except httpx.RequestError as exc:
        logger.error(f"Error de red al enviar texto (Twilio) | to={to_phone} | error={exc}")
        return False


async def send_unsupported_message_response(to_phone: str) -> bool:
    """Responde a mensajes de tipo no soportado (audio, imagen, video, etc.)."""
    return await send_text_message(to_phone, _TIPO_NO_SOPORTADO_MSG)


# ─── Envío de documentos (PDF) ────────────────────────────────────────────
# Twilio descarga el archivo desde la `MediaUrl` con sus propios servidores,
# por lo que la URL debe ser pública y accesible sin auth. Usamos
# /api/v1/media/{token} con un JWT corto firmado (TTL 15 min).


async def send_document_by_url(
    to_phone: str,
    media_url: str,
    *,
    caption: str | None = None,
    timeout: float = 20.0,
) -> bool:
    """Envía un documento (PDF) por WhatsApp vía Twilio usando MediaUrl pública.

    Args:
        to_phone: Teléfono del destinatario (E.164, ej: +50688887777).
        media_url: URL pública desde la que Twilio descarga el PDF.
        caption: Texto opcional que acompaña el documento.
        timeout: Timeout en segundos para la llamada HTTP.

    Returns:
        True si Twilio aceptó el mensaje, False si hubo error.
    """
    data: dict[str, str] = {
        "From": settings.twilio_whatsapp_from,
        "To": _to_whatsapp_address(to_phone),
        "MediaUrl": media_url,
    }
    if caption:
        data["Body"] = caption

    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.post(_messages_url(), data=data, auth=_auth())
            response.raise_for_status()
            sid = response.json().get("sid", "")
            logger.info(
                f"PDF enviado vía Twilio | to={to_phone} | "
                f"media_url={media_url[:80]} | sid={sid}"
            )
            return True
    except httpx.HTTPStatusError as exc:
        logger.error(
            f"Error HTTP al enviar PDF (Twilio) | to={to_phone} | "
            f"status={exc.response.status_code} | body={exc.response.text[:300]}"
        )
        return False
    except httpx.RequestError as exc:
        logger.error(f"Error de red al enviar PDF (Twilio) | to={to_phone} | error={exc}")
        return False
