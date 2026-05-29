from pathlib import Path

import aiofiles

from app.core.logging import logger
from app.services.whatsapp_client import send_document_by_media_id, upload_media


async def enviar_pdf_a_empleado(
    to_phone: str,
    pdf_path: str,
    caption: str | None = None,
) -> bool:
    """Envía un PDF almacenado en el servidor al empleado por WhatsApp.

    Flujo:
    1. Leer el archivo desde pdf_path (ruta local del servidor).
    2. Subir el archivo a WhatsApp Media para obtener un media_id.
    3. Enviar el mensaje de documento usando el media_id.

    Args:
        to_phone: Número de teléfono del empleado (formato internacional sin +).
        pdf_path: Ruta local al archivo PDF (campo archivo_pdf_path de la tabla solicitudes).
        caption: Texto opcional que acompaña al PDF en WhatsApp.

    Returns:
        True si el PDF fue enviado correctamente.

    Raises:
        FileNotFoundError: Si pdf_path no existe.
        ValueError: Si el archivo no es un PDF.
    """
    path = Path(pdf_path)

    if not path.exists():
        logger.error(f"PDF no encontrado | path={pdf_path} | to={to_phone}")
        raise FileNotFoundError(f"Archivo PDF no encontrado: {pdf_path}")

    if path.suffix.lower() != ".pdf":
        logger.error(f"Archivo no es PDF | path={pdf_path}")
        raise ValueError(f"El archivo debe ser un PDF: {pdf_path}")

    filename = path.name
    logger.info(f"Preparando envío de PDF | to={to_phone} | filename={filename}")

    async with aiofiles.open(path, "rb") as f:
        file_bytes = await f.read()

    media_id = await upload_media(
        file_bytes=file_bytes,
        filename=filename,
        mime_type="application/pdf",
    )

    if media_id is None:
        logger.error(f"Falló la subida del PDF | to={to_phone} | filename={filename}")
        return False

    success = await send_document_by_media_id(
        to_phone=to_phone,
        media_id=media_id,
        filename=filename,
        caption=caption,
    )

    if success:
        logger.info(f"PDF enviado exitosamente | to={to_phone} | filename={filename}")
    else:
        logger.error(f"Falló el envío del PDF | to={to_phone} | filename={filename}")

    return success
