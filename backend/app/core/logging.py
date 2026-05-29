import sys

from loguru import logger

from app.config import settings


def setup_logging() -> None:
    """Configura loguru con formato estructurado para el proyecto.

    Remueve el handler por defecto y añade uno a stderr con formato
    coloreado que incluye timestamp, nivel, módulo, función y línea.
    En entorno de desarrollo habilita el modo diagnose para tracebacks
    con valores de variables locales.
    """
    logger.remove()
    logger.add(
        sys.stderr,
        level=settings.log_level.upper(),
        format=(
            "<green>{time:YYYY-MM-DD HH:mm:ss.SSS}</green> | "
            "<level>{level: <8}</level> | "
            "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> | "
            "{message}"
        ),
        colorize=True,
        backtrace=True,
        diagnose=settings.app_env == "development",
    )


__all__ = ["logger", "setup_logging"]
