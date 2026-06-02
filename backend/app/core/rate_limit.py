from fastapi import Request
from slowapi import Limiter

from app.core.logging import logger


def _client_ip(request: Request) -> str:
    """Obtiene la IP real del cliente para aplicar el rate limit.

    Detrás del Gateway/Ingress de Kubernetes el `request.client.host` es la IP
    del proxy, no la del cliente. El proxy (de confianza) inyecta la IP original
    en `X-Forwarded-For` como `cliente, proxy1, proxy2...`; tomamos el primer
    salto. Si no hay header, caemos a la IP de conexión directa.

    Nota de seguridad: confiar en X-Forwarded-For solo es seguro porque el
    tráfico entra siempre por nuestro proxy, que reescribe el header. Sin un
    proxy de confianza al frente, este valor sería falsificable.
    """
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    if request.client is not None:
        return request.client.host
    return "desconocido"


# Limiter compartido por toda la app. Storage en memoria (por proceso):
# en K8s con N réplicas el contador es por-pod, no global. Para un límite
# global real habría que apuntar `storage_uri` a Redis (no está en el stack).
limiter = Limiter(key_func=_client_ip)

logger.debug("Rate limiter inicializado (key=X-Forwarded-For, storage=memoria)")
