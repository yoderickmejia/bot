import httpx
from app.config import settings
from app.core.logging import logger

_GRAPH_API_BASE = "https://graph.facebook.com/v19.0"
_TIPO_NO_SOPORTADO_MSG = (
    "Solo puedo procesar mensajes de texto. "
    "Por favor escribí tu consulta como texto."
)


def _get_headers() -> dict[str, str]:
    """Headers de autenticación para Meta Graph API."""
    return {
        "Authorization": f"Bearer {settings.whatsapp_access_token}",
        "Content-Type": "application/json",
    }


async def send_text_message(
    to_phone: str,
    message: str,
    *,
    timeout: float = 15.0,
) -> bool:
    """Envía un mensaje de texto a un número de WhatsApp.

    Args:
        to_phone: Número de teléfono del destinatario (formato internacional sin +).
        message: Texto a enviar (máx. 4096 caracteres según Meta).
        timeout: Timeout en segundos para la llamada HTTP.

    Returns:
        True si el mensaje se envió correctamente, False si hubo error.
    """
    url = f"{_GRAPH_API_BASE}/{settings.whatsapp_phone_number_id}/messages"
    payload = {
        "messaging_product": "whatsapp",
        "recipient_type": "individual",
        "to": to_phone,
        "type": "text",
        "text": {"body": message},
    }

    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.post(url, json=payload, headers=_get_headers())
            response.raise_for_status()
            logger.info(f"Mensaje de texto enviado | to={to_phone} | chars={len(message)}")
            return True
    except httpx.HTTPStatusError as exc:
        logger.error(
            f"Error HTTP al enviar texto | to={to_phone} | "
            f"status={exc.response.status_code} | body={exc.response.text[:200]}"
        )
        return False
    except httpx.RequestError as exc:
        logger.error(f"Error de red al enviar texto | to={to_phone} | error={exc}")
        return False


async def send_document_by_media_id(
    to_phone: str,
    media_id: str,
    filename: str,
    caption: str | None = None,
    *,
    timeout: float = 15.0,
) -> bool:
    """Envía un documento ya subido a WhatsApp Media usando su media_id.

    Args:
        to_phone: Número de teléfono del destinatario.
        media_id: ID del media ya subido a Meta (obtenido via upload_media).
        filename: Nombre del archivo que verá el empleado.
        caption: Texto opcional que acompaña al documento.
        timeout: Timeout en segundos.

    Returns:
        True si el documento se envió correctamente.
    """
    url = f"{_GRAPH_API_BASE}/{settings.whatsapp_phone_number_id}/messages"
    document_payload: dict = {
        "id": media_id,
        "filename": filename,
    }
    if caption:
        document_payload["caption"] = caption

    payload = {
        "messaging_product": "whatsapp",
        "recipient_type": "individual",
        "to": to_phone,
        "type": "document",
        "document": document_payload,
    }

    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.post(url, json=payload, headers=_get_headers())
            response.raise_for_status()
            logger.info(
                f"Documento enviado | to={to_phone} | "
                f"media_id={media_id} | filename={filename}"
            )
            return True
    except httpx.HTTPStatusError as exc:
        logger.error(
            f"Error HTTP al enviar documento | to={to_phone} | "
            f"status={exc.response.status_code} | body={exc.response.text[:200]}"
        )
        return False
    except httpx.RequestError as exc:
        logger.error(f"Error de red al enviar documento | to={to_phone} | error={exc}")
        return False


async def upload_media(
    file_bytes: bytes,
    filename: str,
    mime_type: str = "application/pdf",
    *,
    timeout: float = 30.0,
) -> str | None:
    """Sube un archivo a WhatsApp Media y retorna el media_id.

    El media_id es temporal (~30 días) y se usa para enviar el documento.

    Args:
        file_bytes: Contenido binario del archivo.
        filename: Nombre del archivo.
        mime_type: MIME type del archivo.
        timeout: Timeout para la subida (puede tardar más para archivos grandes).

    Returns:
        media_id como string, o None si la subida falló.
    """
    url = f"{_GRAPH_API_BASE}/{settings.whatsapp_phone_number_id}/media"
    headers = {"Authorization": f"Bearer {settings.whatsapp_access_token}"}

    files = {
        "file": (filename, file_bytes, mime_type),
        "messaging_product": (None, "whatsapp"),
        "type": (None, mime_type),
    }

    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.post(url, files=files, headers=headers)
            response.raise_for_status()
            media_id: str = response.json()["id"]
            logger.info(f"Media subida | filename={filename} | media_id={media_id}")
            return media_id
    except httpx.HTTPStatusError as exc:
        logger.error(
            f"Error HTTP al subir media | filename={filename} | "
            f"status={exc.response.status_code} | body={exc.response.text[:200]}"
        )
        return None
    except httpx.RequestError as exc:
        logger.error(f"Error de red al subir media | filename={filename} | error={exc}")
        return None


async def send_unsupported_message_response(to_phone: str) -> bool:
    """Responde a mensajes de tipo no soportado (audio, imagen, video, etc.)."""
    return await send_text_message(to_phone, _TIPO_NO_SOPORTADO_MSG)
