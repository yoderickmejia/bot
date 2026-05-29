from typing import Annotated, Any

from fastapi import Depends, HTTPException, Request, status
from jose import JWTError

from app.config import settings
from app.core.logging import logger
from app.core.security import decode_access_token


def get_current_admin(request: Request) -> dict[str, Any]:
    """Extrae y valida el JWT desde la cookie httpOnly `dwn_auth`.

    El frontend nunca ve el token: solo viaja en el header Cookie del request.
    Lanza 401 si no hay cookie o si el token es inválido/expirado.

    Args:
        request: Request actual de FastAPI (para leer cookies).

    Returns:
        Payload del JWT como diccionario (ej: {"sub": email, "rol": rol}).

    Raises:
        HTTPException: 401 si no hay cookie, token inválido o expirado.
    """
    token = request.cookies.get(settings.cookie_name)
    if token is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="No autenticado",
        )

    try:
        return decode_access_token(token)
    except JWTError as exc:
        logger.warning("Token JWT inválido o expirado (cookie)")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Sesión expirada",
        ) from exc


def require_role(role: str):
    """Dependency factory: verifica que el admin autenticado tenga el rol requerido.

    El rol "admin" tiene acceso a todos los endpoints (incluidos los de "viewer").
    El rol "viewer" solo accede a endpoints marcados con require_role("viewer").
    require_role("admin") rechaza a usuarios con rol "viewer".

    Uso::

        @router.get("/ruta")
        async def mi_endpoint(current_admin = Depends(require_role("admin"))):
            ...

    Args:
        role: Rol requerido para acceder al endpoint. Valores: "admin", "viewer".

    Returns:
        Dependency callable que valida el rol y retorna el payload del admin.
    """

    def _check_role(
        current_admin: Annotated[dict[str, Any], Depends(get_current_admin)],
    ) -> dict[str, Any]:
        admin_role = current_admin.get("rol")
        # admin puede acceder a todo lo que viewer puede
        if admin_role != role and not (role == "viewer" and admin_role == "admin"):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Se requiere rol '{role}'. Tu rol actual es '{admin_role}'.",
            )
        return current_admin

    return _check_role
