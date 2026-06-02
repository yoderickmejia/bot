"""Tokens cortos firmados para servir PDFs públicamente a Twilio.

Twilio descarga el MediaUrl desde sus servidores sin auth — el archivo NO puede
estar tras login. Para no exponer los PDFs eternamente generamos un JWT corto
(15 min) que el endpoint público `/api/v1/media/{token}` valida antes de servir.

El token ata el archivo a una solicitud específica: si el token es válido
pero la solicitud no tiene PDF, se devuelve 404.
"""

from datetime import datetime, timedelta, timezone
from typing import Any
import uuid

from jose import JWTError, jwt

from app.config import settings

_AUDIENCE = "media.pdf"
_DEFAULT_TTL_MINUTES = 15


def create_media_token(
    solicitud_id: uuid.UUID,
    *,
    ttl_minutes: int = _DEFAULT_TTL_MINUTES,
) -> str:
    """Genera un JWT corto que autoriza descargar el PDF de una solicitud."""
    now = datetime.now(timezone.utc)
    claims: dict[str, Any] = {
        "sub": str(solicitud_id),
        "aud": _AUDIENCE,
        "iat": now,
        "exp": now + timedelta(minutes=ttl_minutes),
    }
    return jwt.encode(
        claims,
        settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm,
    )


def verify_media_token(token: str) -> uuid.UUID:
    """Decodifica el token y devuelve el solicitud_id. Lanza JWTError si es inválido."""
    payload = jwt.decode(
        token,
        settings.jwt_secret_key,
        algorithms=[settings.jwt_algorithm],
        audience=_AUDIENCE,
    )
    sub = payload.get("sub")
    if not sub:
        raise JWTError("Token sin sub")
    try:
        return uuid.UUID(sub)
    except (ValueError, TypeError) as exc:
        raise JWTError("sub no es un UUID válido") from exc
