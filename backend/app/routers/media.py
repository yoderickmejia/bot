"""Endpoint público (sin auth) que sirve PDFs a Twilio mediante un token corto.

Twilio descarga el archivo desde sus servidores cuando construye el mensaje
con MediaUrl, por lo que NO puede ir tras login. El token JWT (TTL 15 min)
es el único gate.
"""

from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import FileResponse
from jose import JWTError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import logger
from app.core.media_tokens import verify_media_token
from app.db.postgres import get_db_session
from app.models.solicitud import Solicitud

router = APIRouter(tags=["media"])


@router.get("/media/{token}")
async def descargar_pdf_publico(
    token: str,
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> FileResponse:
    """Sirve el PDF de la solicitud referida por el token. Lo descarga Twilio."""
    try:
        solicitud_id = verify_media_token(token)
    except JWTError as exc:
        logger.warning(f"Token de media inválido o expirado | error={exc}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token inválido o expirado",
        ) from exc

    result = await db.execute(select(Solicitud).where(Solicitud.id == solicitud_id))
    sol = result.scalar_one_or_none()
    if sol is None or not sol.archivo_pdf_path:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="PDF no disponible",
        )

    path = Path(sol.archivo_pdf_path)
    if not path.exists():
        raise HTTPException(
            status_code=status.HTTP_410_GONE,
            detail="El archivo PDF ya no está en el servidor",
        )

    logger.info(
        f"Sirviendo PDF público (Twilio) | solicitud_id={solicitud_id} | path={path.name}"
    )
    return FileResponse(
        path,
        media_type="application/pdf",
        filename=path.name,
        headers={"Content-Disposition": f'inline; filename="{path.name}"'},
    )
