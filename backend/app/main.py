from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from app.config import settings
from app.core.csrf import OriginValidationMiddleware
from app.core.logging import logger, setup_logging
from app.core.rate_limit import limiter
from app.db.postgres import engine
from app.routers import media, webhook
from app.routers.admin import auth as admin_auth
from app.routers.admin import conversaciones as admin_conversaciones
from app.routers.admin import dashboard as admin_dashboard
from app.routers.admin import empleados as admin_empleados
from app.routers.admin import sesiones as admin_sesiones
from app.routers.admin import solicitudes as admin_solicitudes


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Maneja el ciclo de vida de la aplicación FastAPI.

    En el arranque configura el logging y verifica la disponibilidad de Ollama.
    Al cerrar libera el pool de conexiones de PostgreSQL y loguea el shutdown.
    """
    setup_logging()
    logger.info(f"Iniciando chatbot-rrhh backend (env={settings.app_env})")

    # Health check de Ollama (no bloqueante: loguea pero no falla el arranque)
    await _check_ollama_health()

    yield

    logger.info("Cerrando backend...")
    await engine.dispose()


async def _check_ollama_health() -> None:
    """Verifica que Ollama responda. Loguea warning si no, pero no bloquea el arranque."""
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.get(f"{settings.ollama_url}/api/tags")
            if response.status_code == 200:
                models = response.json().get("models", [])
                model_names = [m.get("name", "") for m in models]
                logger.info(f"Ollama disponible. Modelos: {model_names}")
                if not any(settings.ollama_model in name for name in model_names):
                    logger.warning(
                        f"Modelo '{settings.ollama_model}' no encontrado en Ollama. "
                        f"Modelos disponibles: {model_names}"
                    )
            else:
                logger.warning(f"Ollama respondió con status {response.status_code}")
    except httpx.RequestError as exc:
        logger.warning(f"No se pudo conectar a Ollama en {settings.ollama_url}: {exc}")


app = FastAPI(
    title="Chatbot RRHH API",
    description="API del chatbot de Recursos Humanos para WhatsApp",
    version="1.0.0",
    docs_url="/docs" if settings.app_env == "development" else None,
    redoc_url="/redoc" if settings.app_env == "development" else None,
    lifespan=lifespan,
)

# Rate limiting: registra el limiter y el handler que responde 429 cuando se
# excede el límite (ej: registros por IP). El limiter se importa en los routers.
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# Middlewares: se aplican en orden inverso al de adición.
# OriginValidationMiddleware se agrega primero → corre DESPUÉS de CORS
# para que el preflight OPTIONS sea manejado por CORS sin pasar por CSRF.
app.add_middleware(
    OriginValidationMiddleware,
    allowed_origins=settings.frontend_origins_list,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.frontend_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health", tags=["system"])
async def health_check() -> dict[str, str]:
    """Endpoint de health check para Kubernetes readiness/liveness probes."""
    return {"status": "ok"}


app.include_router(webhook.router, prefix="/api/v1")
app.include_router(media.router, prefix="/api/v1")
app.include_router(admin_auth.router, prefix="/api/v1/admin")
app.include_router(admin_dashboard.router, prefix="/api/v1/admin")
app.include_router(admin_sesiones.router, prefix="/api/v1/admin")
app.include_router(admin_solicitudes.router, prefix="/api/v1/admin")
app.include_router(admin_conversaciones.router, prefix="/api/v1/admin")
app.include_router(admin_empleados.router, prefix="/api/v1/admin")
