"""Diagnóstico de las queries a Eikon (SQL Server, vista dbo.vfrhma010).

Prueba la conexión y ejecuta TODAS las queries reales de app.db.sqlserver
contra la base de Eikon, mostrando los resultados. Importa las funciones de
producción (no las reimplementa), así que verifica el SQL y el mapeo de
columnas tal cual corren en la app.

Uso (desde backend/, con .env configurado y ODBC Driver 18 instalado):
    python -m scripts.probar_eikon                      # auto-muestrea un empleado de la vista
    python -m scripts.probar_eikon <cedula> <numero>    # con un caso específico

Ejemplo:
    python -m scripts.probar_eikon 108-0003483-6 10369
"""
import asyncio
import re
import sys

import pyodbc

from app.config import settings
from app.db import sqlserver as q


def _mask(cs: str) -> str:
    """Oculta el password en el connection string para imprimirlo."""
    return re.sub(r"PWD=[^;]*", "PWD=****", cs)


def _check_conexion() -> bool:
    print("\n[0] Conexión")
    print(f"    Drivers ODBC instalados : {pyodbc.drivers()}")
    print(f"    Connection string       : {_mask(settings.sqlserver_connection_string)}")
    try:
        with pyodbc.connect(settings.sqlserver_connection_string, timeout=10) as conn:
            cur = conn.cursor()
            cur.execute("SELECT @@VERSION")
            print(f"    ✓ Conectado            : {cur.fetchone()[0].splitlines()[0]}")
            cur.execute(f"SELECT COUNT(*) FROM {q._VISTA_EMPLEADOS}")  # noqa: S608
            print(f"    ✓ Vista accesible      : {q._VISTA_EMPLEADOS} ({cur.fetchone()[0]} filas)")
        return True
    except Exception as exc:  # noqa: BLE001
        print(f"    ✗ FALLO de conexión    : {type(exc).__name__}: {exc}")
        return False


def _auto_muestrear() -> tuple[str, str] | None:
    """Saca una cédula+número reales de la propia vista para no depender de input."""
    try:
        with pyodbc.connect(settings.sqlserver_connection_string, timeout=10) as conn:
            cur = conn.cursor()
            cur.execute(
                "SELECT TOP 1 LTRIM(RTRIM(Maecedun)), LTRIM(RTRIM(Maenume)) "  # noqa: S608
                f"FROM {q._VISTA_EMPLEADOS} "
                "WHERE LTRIM(RTRIM(ISNULL(Maecedun, ''))) <> '' "
                "AND LTRIM(RTRIM(ISNULL(Maenume, ''))) <> ''"
            )
            row = cur.fetchone()
            return (str(row[0]), str(row[1])) if row else None
    except Exception as exc:  # noqa: BLE001
        print(f"    ✗ No se pudo auto-muestrear: {exc}")
        return None


async def main(cedula: str | None, numero: str | None) -> None:
    if not _check_conexion():
        print("\nAbortando: no hay conexión a Eikon.")
        sys.exit(1)

    if not cedula or not numero:
        muestra = _auto_muestrear()
        if muestra is None:
            print("\nNo hay datos en la vista para auto-muestrear. Pasá cédula y número a mano.")
            sys.exit(1)
        cedula, numero = muestra
        print(f"\n(Auto-muestreado de la vista) cédula={cedula} | número={numero}")

    print("\n[1] fetch_empleado_by_cedula(cedula)")
    emp = await q.fetch_empleado_by_cedula(cedula)
    print(f"    {emp if emp else '✗ no encontrado'}")

    print("\n[2] fetch_empleado_by_cedula_and_numero(cedula, numero)  ← auth")
    emp2 = await q.fetch_empleado_by_cedula_and_numero(cedula, numero)
    print(f"    {emp2 if emp2 else '✗ credenciales no validan'}")

    print("\n[3] count_empleados_total()")
    print(f"    {await q.count_empleados_total()}")

    print("\n[4] count_empleados_by_sucursal()  (top 5)")
    suc = await q.count_empleados_by_sucursal()
    if suc is None:
        print("    ✗ None (la columna of_descri no está disponible)")
    else:
        for nombre, n in suc[:5]:
            print(f"    {nombre}: {n}")

    print("\n[5] fetch_empleados_by_cedulas([cedula])  ← batch")
    batch = await q.fetch_empleados_by_cedulas([cedula])
    print(f"    {batch if batch else '✗ vacío'}")

    print("\n[6] fetch_empleado_by_cedula_o_numero  ← endpoint de búsqueda (OR)")
    por_cedula = await q.fetch_empleado_by_cedula_o_numero(cedula)
    print(f"    buscando por cédula '{cedula}': {por_cedula if por_cedula else '✗ no encontrado'}")
    por_numero = await q.fetch_empleado_by_cedula_o_numero(numero)
    print(f"    buscando por número '{numero}': {por_numero if por_numero else '✗ no encontrado'}")

    print("\nListo.")


if __name__ == "__main__":
    arg_cedula = sys.argv[1] if len(sys.argv) > 1 else None
    arg_numero = sys.argv[2] if len(sys.argv) > 2 else None
    asyncio.run(main(arg_cedula, arg_numero))
