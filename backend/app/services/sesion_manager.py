from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import logger
from app.models.sesion import Sesion

_TIMEOUT_DESLIZANTE_MIN = 20
_TIMEOUT_ABSOLUTO_HS = 8


def _ahora() -> datetime:
    return datetime.now(timezone.utc)


async def get_sesion_activa(db: AsyncSession, telefono_whatsapp: str) -> Sesion | None:
    """Busca y valida la sesión activa de un número de WhatsApp.

    Verifica tanto el timeout deslizante (expira_en) como el absoluto (8h).
    Si la sesión existe pero expiró por cualquiera de los dos criterios,
    la elimina de la base de datos y retorna None.

    Args:
        db: AsyncSession de PostgreSQL.
        telefono_whatsapp: Número de teléfono en formato internacional.

    Returns:
        Sesion activa, o None si no existe o expiró.
    """
    result = await db.execute(
        select(Sesion).where(Sesion.telefono_whatsapp == telefono_whatsapp)
    )
    sesion = result.scalar_one_or_none()

    if sesion is None:
        return None

    ahora = _ahora()

    # Timeout deslizante
    if sesion.expira_en < ahora:
        logger.info(
            f"Sesión expirada (timeout deslizante) | telefono={telefono_whatsapp}"
        )
        await db.delete(sesion)
        await db.flush()
        return None

    # Timeout absoluto (8 horas desde creación)
    if (ahora - sesion.creada_en) > timedelta(hours=_TIMEOUT_ABSOLUTO_HS):
        logger.info(
            f"Sesión expirada (timeout absoluto {_TIMEOUT_ABSOLUTO_HS}h) | "
            f"telefono={telefono_whatsapp}"
        )
        await db.delete(sesion)
        await db.flush()
        return None

    return sesion


async def crear_sesion(db: AsyncSession, telefono_whatsapp: str) -> Sesion:
    """Crea una nueva sesión para el número de WhatsApp.

    La sesión inicia en paso='saludo' y no autenticada.

    Args:
        db: AsyncSession de PostgreSQL.
        telefono_whatsapp: Número de teléfono en formato internacional.

    Returns:
        La nueva Sesion creada.
    """
    ahora = _ahora()
    sesion = Sesion(
        telefono_whatsapp=telefono_whatsapp,
        expira_en=ahora + timedelta(minutes=_TIMEOUT_DESLIZANTE_MIN),
    )
    db.add(sesion)
    await db.flush()
    logger.info(
        f"Sesión creada | telefono={telefono_whatsapp} | "
        f"expira_en={sesion.expira_en.isoformat()}"
    )
    return sesion


async def renovar_sesion(db: AsyncSession, sesion: Sesion) -> None:
    """Renueva el timeout deslizante de una sesión activa.

    Debe llamarse en cada mensaje recibido del empleado.
    """
    ahora = _ahora()
    sesion.expira_en = ahora + timedelta(minutes=_TIMEOUT_DESLIZANTE_MIN)
    sesion.ultimo_mensaje = ahora
    await db.flush()


async def marcar_autenticado(
    db: AsyncSession, sesion: Sesion, cedula: str
) -> None:
    """Transiciona la sesión al estado autenticado.

    Limpia paso_temporal y registra la cédula verificada.
    """
    sesion.cedula = cedula
    sesion.autenticado = True
    sesion.paso = "autenticado"
    sesion.paso_temporal = {}
    await db.flush()
    logger.info(
        f"Empleado autenticado | telefono={sesion.telefono_whatsapp} | "
        f"cedula={cedula[:4]}****"
    )


async def revocar_sesion(db: AsyncSession, telefono_whatsapp: str) -> bool:
    """Revoca (elimina) una sesión manualmente desde el portal admin.

    Args:
        db: AsyncSession de PostgreSQL.
        telefono_whatsapp: Número del empleado cuya sesión se revoca.

    Returns:
        True si la sesión existía y fue eliminada, False si no existía.
    """
    result = await db.execute(
        select(Sesion).where(Sesion.telefono_whatsapp == telefono_whatsapp)
    )
    sesion = result.scalar_one_or_none()
    if sesion is None:
        return False
    await db.delete(sesion)
    await db.flush()
    logger.info(f"Sesión revocada manualmente | telefono={telefono_whatsapp}")
    return True
