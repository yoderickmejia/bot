from datetime import datetime, timedelta, timezone

from sqlalchemy import and_, select, text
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
    Si la sesión expiró, hace soft-delete (set terminada_en) y retorna None,
    preservando la fila para que las KPIs históricas no pierdan el dato.

    Args:
        db: AsyncSession de PostgreSQL.
        telefono_whatsapp: Número de teléfono en formato internacional.

    Returns:
        Sesion activa (terminada_en IS NULL), o None si no existe o expiró.
    """
    result = await db.execute(
        select(Sesion).where(
            and_(
                Sesion.telefono_whatsapp == telefono_whatsapp,
                Sesion.terminada_en.is_(None),
            )
        )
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
        sesion.terminada_en = ahora
        await db.flush()
        return None

    # Timeout absoluto (8 horas desde creación)
    if (ahora - sesion.creada_en) > timedelta(hours=_TIMEOUT_ABSOLUTO_HS):
        logger.info(
            f"Sesión expirada (timeout absoluto {_TIMEOUT_ABSOLUTO_HS}h) | "
            f"telefono={telefono_whatsapp}"
        )
        sesion.terminada_en = ahora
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


async def get_or_create_sesion(
    db: AsyncSession, telefono_whatsapp: str
) -> tuple[Sesion, bool]:
    """Devuelve la sesión activa o crea una nueva, atómicamente.

    Adquiere un advisory lock transaccional sobre `hashtext(telefono)` para
    serializar el flujo SELECT→INSERT cuando llegan webhooks concurrentes
    del mismo número. El lock se libera automáticamente al hacer commit.

    Returns:
        (sesion, nueva): la sesión activa y un bool indicando si se creó ahora.
    """
    await db.execute(
        text("SELECT pg_advisory_xact_lock(hashtext(:tel))"),
        {"tel": telefono_whatsapp},
    )
    sesion = await get_sesion_activa(db, telefono_whatsapp)
    if sesion is not None:
        return sesion, False
    return await crear_sesion(db, telefono_whatsapp), True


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
    """Revoca la sesión activa de un teléfono (soft delete).

    Marca terminada_en = now() en vez de borrar la fila, para preservar el
    histórico en las KPIs (Sesiones hoy, Tiempo promedio).

    Args:
        db: AsyncSession de PostgreSQL.
        telefono_whatsapp: Número del empleado cuya sesión se revoca.

    Returns:
        True si había sesión activa y fue revocada, False si no había.
    """
    result = await db.execute(
        select(Sesion).where(
            and_(
                Sesion.telefono_whatsapp == telefono_whatsapp,
                Sesion.terminada_en.is_(None),
            )
        )
    )
    sesion = result.scalar_one_or_none()
    if sesion is None:
        return False
    sesion.terminada_en = _ahora()
    await db.flush()
    logger.info(f"Sesión revocada manualmente | telefono={telefono_whatsapp}")
    return True
