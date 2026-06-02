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


# ── Vista de empleados (sistema Eikon) ────────────────────────────────────────
# La fuente real de empleados es la vista dbo.vfrhma010 (base qa_eikon_k8s), cuyas
# columnas usan nombres crípticos. Las mapeamos con alias a los campos que espera
# app.schemas.empleado.Empleado. Las columnas son CHAR con padding → LTRIM/RTRIM.
_VISTA_EMPLEADOS = "dbo.vfrhma010"

_COLS_EMPLEADO = (
    "LTRIM(RTRIM(Maecedun)) AS cedula, "
    "LTRIM(RTRIM(Maenume)) AS numero_empleado, "
    "NULLIF(LTRIM(RTRIM(Maenomb)), '') AS nombre, "
    "NULLIF(LTRIM(RTRIM(Maeapel)), '') AS apellido, "
    "NULLIF(LTRIM(RTRIM(puetitu)), '') AS cargo, "
    "NULLIF(LTRIM(RTRIM(of_descri)), '') AS departamento, "
    "CAST(Maefein AS date) AS fecha_ingreso"
)

# Compara la cédula ignorando guiones y espacios: el empleado puede escribirla en
# WhatsApp con o sin guiones (ej. "108-0003483-6" o "10800034836").
_WHERE_CEDULA = (
    "WHERE REPLACE(REPLACE(LTRIM(RTRIM(Maecedun)), '-', ''), ' ', '') "
    "= REPLACE(REPLACE(LTRIM(RTRIM(?)), '-', ''), ' ', '')"
)

# El número de empleado en la vista lleva ceros a la izquierda ('00010369'); el
# empleado suele escribirlo sin ellos ('10369'). Se comparan con padding a 8.
_AND_NUMERO = (
    "AND RIGHT('00000000' + LTRIM(RTRIM(Maenume)), 8) "
    "= RIGHT('00000000' + LTRIM(RTRIM(?)), 8)"
)

# Ante registros duplicados de la vista, prioriza el empleado activo (sin salida).
_ORDER_ACTIVO = (
    "ORDER BY CASE WHEN LTRIM(RTRIM(ISNULL(Maensalida, ''))) = '' THEN 0 ELSE 1 END"
)

# Búsqueda con UN solo término que puede ser cédula O número de empleado: matchea
# cualquiera de los dos. La cédula se compara sin guiones/espacios; el número con
# padding a 8 ceros. El mismo término entra como parámetro en ambos lados (?, ?).
_WHERE_CEDULA_O_NUMERO = (
    "WHERE REPLACE(REPLACE(LTRIM(RTRIM(Maecedun)), '-', ''), ' ', '') "
    "= REPLACE(REPLACE(LTRIM(RTRIM(?)), '-', ''), ' ', '') "
    "OR RIGHT('00000000' + LTRIM(RTRIM(Maenume)), 8) "
    "= RIGHT('00000000' + LTRIM(RTRIM(?)), 8)"
)


def _normalizar_cedula(cedula: str) -> str:
    """Quita guiones y espacios para comparar/indexar cédulas de forma robusta."""
    return cedula.replace("-", "").replace(" ", "").strip()


def _fetch_empleado_by_cedula_sync(cedula: str) -> dict[str, Any] | None:
    """Consulta sync un empleado por cédula en la vista vfrhma010. Solo uso interno."""
    with _sql_server_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            f"SELECT TOP 1 {_COLS_EMPLEADO} FROM {_VISTA_EMPLEADOS} "  # noqa: S608
            f"{_WHERE_CEDULA} {_ORDER_ACTIVO}",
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
    """Verifica credenciales (cédula + número de empleado) en vfrhma010. Solo uso interno."""
    with _sql_server_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            f"SELECT TOP 1 {_COLS_EMPLEADO} FROM {_VISTA_EMPLEADOS} "  # noqa: S608
            f"{_WHERE_CEDULA} {_AND_NUMERO} {_ORDER_ACTIVO}",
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


def _fetch_empleado_by_cedula_o_numero_sync(termino: str) -> dict[str, Any] | None:
    """Busca un empleado en vfrhma010 cuyo término sea su cédula O su número. Solo uso interno."""
    with _sql_server_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            f"SELECT TOP 1 {_COLS_EMPLEADO} FROM {_VISTA_EMPLEADOS} "  # noqa: S608
            f"{_WHERE_CEDULA_O_NUMERO} {_ORDER_ACTIVO}",
            (termino, termino),
        )
        row = cursor.fetchone()
        if row is None:
            return None
        columns = [col[0] for col in cursor.description]
        return dict(zip(columns, row))


async def fetch_empleado_by_cedula_o_numero(termino: str) -> dict[str, Any] | None:
    """Busca un empleado por cédula O número de empleado (un único término de búsqueda).

    Usado por el endpoint admin de búsqueda de empleados. El término matchea
    contra la cédula (sin guiones/espacios) o contra el número (padding a 8).
    """
    logger.debug(f"Buscando empleado por cédula/número | termino={termino[:4]}****")
    return await asyncio.to_thread(_fetch_empleado_by_cedula_o_numero_sync, termino)


# ── Agregaciones para dashboard ──────────────────────────────────────────────


def _count_empleados_total_sync() -> int:
    """Cuenta empleados distintos (por cédula) en la vista vfrhma010."""
    with _sql_server_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT COUNT(DISTINCT LTRIM(RTRIM(Maecedun))) "  # noqa: S608
            f"FROM {_VISTA_EMPLEADOS} "
            "WHERE LTRIM(RTRIM(ISNULL(Maecedun, ''))) <> ''"
        )
        row = cursor.fetchone()
        return int(row[0]) if row else 0


def _count_empleados_by_sucursal_sync() -> list[tuple[str, int]] | None:
    """Agrupa empleados por oficina (of_descri) en vfrhma010.

    Cuenta cédulas distintas por oficina. Retorna None si la query falla
    — frontend muestra mensaje de feature no disponible.
    """
    try:
        with _sql_server_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT LTRIM(RTRIM(of_descri)), "  # noqa: S608
                "COUNT(DISTINCT LTRIM(RTRIM(Maecedun))) "
                f"FROM {_VISTA_EMPLEADOS} "
                "WHERE LTRIM(RTRIM(ISNULL(of_descri, ''))) <> '' "
                "GROUP BY LTRIM(RTRIM(of_descri)) "
                "ORDER BY COUNT(DISTINCT LTRIM(RTRIM(Maecedun))) DESC"
            )
            return [(str(row[0]), int(row[1])) for row in cursor.fetchall()]
    except pyodbc.Error as exc:
        logger.warning(f"No se pudo agrupar empleados por oficina (error SQL): {exc}")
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
    """Trae varios empleados de vfrhma010 en una sola query (cédula normalizada IN).

    Retorna dict[cedula_normalizada → dict_row]. Las claves se normalizan (sin
    guiones/espacios) para que el lookup del caller coincida sin importar el
    formato en que se guardó la cédula. Cédulas no encontradas no aparecen.
    """
    if not cedulas:
        return {}
    normalizadas = [_normalizar_cedula(c) for c in cedulas]
    placeholders = ",".join(["?"] * len(normalizadas))
    with _sql_server_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            f"SELECT {_COLS_EMPLEADO} FROM {_VISTA_EMPLEADOS} "  # noqa: S608
            "WHERE REPLACE(REPLACE(LTRIM(RTRIM(Maecedun)), '-', ''), ' ', '') "
            f"IN ({placeholders})",
            normalizadas,
        )
        columns = [col[0] for col in cursor.description]
        cedula_idx = columns.index("cedula")
        resultado: dict[str, dict[str, Any]] = {}
        for row in cursor.fetchall():
            fila = dict(zip(columns, row, strict=True))
            resultado.setdefault(_normalizar_cedula(str(row[cedula_idx])), fila)
        return resultado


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
