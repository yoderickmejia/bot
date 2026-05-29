from collections.abc import Awaitable, Callable

from fastapi import Request
from fastapi.responses import JSONResponse, Response
from starlette.middleware.base import BaseHTTPMiddleware

from app.core.logging import logger


class OriginValidationMiddleware(BaseHTTPMiddleware):
    """CSRF protection: valida el header Origin en mutations del portal admin.

    Solo aplica a rutas bajo `/api/v1/admin` con métodos POST/PUT/DELETE/PATCH.
    El webhook de WhatsApp (`/api/v1/webhook`) queda explícitamente exento
    porque Meta no envía un Origin que coincida con nuestros dominios.

    Si el request no incluye header Origin o el Origin no está en la lista
    permitida, se rechaza con HTTP 403.
    """

    PROTECTED_PREFIX = "/api/v1/admin"
    PROTECTED_METHODS: frozenset[str] = frozenset({"POST", "PUT", "DELETE", "PATCH"})

    def __init__(self, app, allowed_origins: list[str]) -> None:
        super().__init__(app)
        self.allowed_origins: set[str] = set(allowed_origins)

    async def dispatch(
        self,
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        # Filtros rápidos: si no aplica, dejar pasar sin overhead
        if not request.url.path.startswith(self.PROTECTED_PREFIX):
            return await call_next(request)
        if request.method not in self.PROTECTED_METHODS:
            return await call_next(request)

        origin = request.headers.get("origin")

        if origin is None:
            logger.warning(
                f"CSRF block: request sin header Origin | "
                f"path={request.url.path} method={request.method}"
            )
            return JSONResponse(
                status_code=403,
                content={"detail": "Header Origin requerido para esta operación"},
            )

        if origin not in self.allowed_origins:
            logger.warning(
                f"CSRF block: Origin no permitido | "
                f"origin={origin} path={request.url.path}"
            )
            return JSONResponse(
                status_code=403,
                content={"detail": "Origin no permitido"},
            )

        return await call_next(request)
