"""Generación de números de caso cortos y legibles para las solicitudes.

El UUID interno es ideal como PK pero ilegible en WhatsApp. Acá generamos un
código corto (8 caracteres) con un alfabeto sin caracteres ambiguos (sin
0/O/1/l/i) para que el empleado pueda dictarlo o copiarlo sin errores.
"""
import secrets

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import logger
from app.models.solicitud import Solicitud

# Alfabeto sin caracteres ambiguos (Crockford-ish): nada de 0, O, 1, l, I.
_ALFABETO = "23456789abcdefghjkmnpqrstuvwxyz"
_LARGO = 8
_MAX_INTENTOS = 5


def nuevo_codigo() -> str:
    """Genera un código de caso aleatorio (no garantiza unicidad por sí solo)."""
    return "".join(secrets.choice(_ALFABETO) for _ in range(_LARGO))


async def generar_numero_caso_unico(db: AsyncSession) -> str:
    """Genera un número de caso único verificando contra la BD.

    Reintenta ante una colisión (extremadamente improbable con 31^8 combinaciones).
    Si tras varios intentos no logra uno libre, lanza RuntimeError.
    """
    for _ in range(_MAX_INTENTOS):
        codigo = nuevo_codigo()
        existe = await db.execute(
            select(Solicitud.id).where(Solicitud.numero_caso == codigo)
        )
        if existe.scalar_one_or_none() is None:
            return codigo
        logger.warning(f"Colisión de número de caso, reintentando | codigo={codigo}")

    raise RuntimeError(
        "No se pudo generar un número de caso único tras varios intentos."
    )
