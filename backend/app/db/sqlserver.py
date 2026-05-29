import asyncio
from collections.abc import Generator
from contextlib import contextmanager
from typing import Any
import pyodbc
from app.config import settings
from app.core.logging import logger


def _get_connection() -> pyodbc.Connection:
    """Abre una conexión pyodbc a SQL Server. Solo uso interno (sync)."""
    return pyodbc.connect(settings.sqlserver_connection_string, timeout=10)


@contextmanager
def _sql_server_connection() -> Generator[pyodbc.Connection, None, None]:
    """Context manager sync para conexiones SQL Server."""
    conn = _get_connection()
    try:
        yield conn
    finally:
        conn.close()


def _fetch_empleado_by_cedula_sync(cedula: str) -> dict[str, Any] | None:
    """Consulta sync un empleado por cédula. Solo uso interno."""
    with _sql_server_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT * FROM empleados WHERE cedula = ?",
            (cedula,),
        )
        row = cursor.fetchone()
        if row is None:
            return None
        columns = [col[0] for col in cursor.description]
        return dict(zip(columns, row))


def _fetch_empleado_by_cedula_and_numero_sync(
    cedula: str, numero_empleado: str
) -> dict[str, Any] | None:
    """Consulta sync un empleado verificando cedula + numero_empleado. Solo uso interno."""
    with _sql_server_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT * FROM empleados WHERE cedula = ? AND numero_empleado = ?",
            (cedula, numero_empleado),
        )
        row = cursor.fetchone()
        if row is None:
            return None
        columns = [col[0] for col in cursor.description]
        return dict(zip(columns, row))


async def fetch_empleado_by_cedula(cedula: str) -> dict[str, Any] | None:
    """Consulta async un empleado por cédula en SQL Server (read-only).

    Envuelve la llamada sync en asyncio.to_thread para no bloquear el event loop.
    SEGURIDAD: siempre filtra por la cédula de la sesión autenticada.
    """
    logger.debug(f"Consultando empleado en SQL Server | cedula={cedula[:4]}****")
    return await asyncio.to_thread(_fetch_empleado_by_cedula_sync, cedula)


async def fetch_empleado_by_cedula_and_numero(
    cedula: str, numero_empleado: str
) -> dict[str, Any] | None:
    """Verifica las credenciales del empleado (cedula + numero_empleado) en SQL Server.

    Usado durante el flujo de autenticación en 3 pasos.
    """
    logger.debug(f"Verificando credenciales empleado | cedula={cedula[:4]}****")
    return await asyncio.to_thread(
        _fetch_empleado_by_cedula_and_numero_sync, cedula, numero_empleado
    )


# ── Agregaciones para dashboard ──────────────────────────────────────────────


def _count_empleados_total_sync() -> int:
    """COUNT(*) sync sobre la tabla empleados."""
    with _sql_server_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM empleados")
        row = cursor.fetchone()
        return int(row[0]) if row else 0


def _count_empleados_by_sucursal_sync() -> list[tuple[str, int]] | None:
    """Agrupa empleados por sucursal. Retorna None si el campo `sucursal`
    no existe en la tabla — frontend muestra mensaje de feature no disponible.
    """
    try:
        with _sql_server_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT sucursal, COUNT(*) FROM empleados "
                "WHERE sucursal IS NOT NULL "
                "GROUP BY sucursal "
                "ORDER BY COUNT(*) DESC"
            )
            return [(str(row[0]), int(row[1])) for row in cursor.fetchall()]
    except pyodbc.Error as exc:
        logger.warning(
            "No se pudo agrupar empleados por sucursal "
            f"(campo no existe o error SQL): {exc}"
        )
        return None


async def count_empleados_total() -> int:
    """Cuenta total de empleados en SQL Server. Retorna 0 si la query falla."""
    try:
        return await asyncio.to_thread(_count_empleados_total_sync)
    except Exception as exc:
        logger.warning(f"Error contando empleados en SQL Server: {exc}")
        return 0


async def count_empleados_by_sucursal() -> list[tuple[str, int]] | None:
    """Cuenta empleados por sucursal. None si el campo no existe."""
    try:
        return await asyncio.to_thread(_count_empleados_by_sucursal_sync)
    except Exception as exc:
        logger.warning(f"Error agrupando empleados por sucursal: {exc}")
        return None


# ── Batch lookup para enriquecer listas ──────────────────────────────────────


def _fetch_empleados_by_cedulas_sync(
    cedulas: list[str],
) -> dict[str, dict[str, Any]]:
    """Trae varios empleados en una sola query con WHERE cedula IN (...).

    Retorna dict[cedula → dict_row]. Cédulas no encontradas no aparecen en el dict.
    """
    if not cedulas:
        return {}
    placeholders = ",".join(["?"] * len(cedulas))
    with _sql_server_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            f"SELECT * FROM empleados WHERE cedula IN ({placeholders})",  # noqa: S608
            cedulas,
        )
        columns = [col[0] for col in cursor.description]
        cedula_idx = columns.index("cedula")
        return {
            str(row[cedula_idx]): dict(zip(columns, row, strict=True))
            for row in cursor.fetchall()
        }


async def fetch_empleados_by_cedulas(
    cedulas: list[str],
) -> dict[str, dict[str, Any]]:
    """Trae empleados en batch desde SQL Server.

    Usado para enriquecer listas de solicitudes con datos del empleado
    (nombre, cargo, sucursal) sin hacer N queries.

    Retorna dict[cedula → empleado_dict]. Si falla, retorna dict vacío y
    loguea warning (frontend muestra solo la cédula).
    """
    if not cedulas:
        return {}
    try:
        return await asyncio.to_thread(_fetch_empleados_by_cedulas_sync, cedulas)
    except Exception as exc:
        logger.warning(
            f"Error en batch lookup de empleados ({len(cedulas)} cedulas): {exc}"
        )
        return {}
