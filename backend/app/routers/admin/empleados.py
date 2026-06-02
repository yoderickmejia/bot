from typing import Annotated, Any

import pyodbc
from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.core.logging import logger
from app.core.roles import require_role
from app.db.sqlserver import fetch_empleado_by_cedula_o_numero
from app.schemas.empleado import Empleado, EmpleadoBusqueda

router = APIRouter(tags=["admin-empleados"])


@router.get("/empleados/buscar", response_model=EmpleadoBusqueda)
async def buscar_empleado(
    _: Annotated[dict[str, Any], Depends(require_role("viewer"))],
    q: Annotated[
        str,
        Query(
            min_length=1,
            description="Cédula o número de empleado a buscar en la vista vfrhma010",
        ),
    ],
) -> EmpleadoBusqueda:
    """Busca un empleado en Eikon (vista vfrhma010) por cédula O número de empleado.

    Un único término `q` matchea contra la cédula (ignorando guiones/espacios) o
    contra el número de empleado (ignorando ceros a la izquierda). Devuelve el
    primer empleado activo que coincida.

    Respuestas:
      - 200: empleado encontrado.
      - 404: ningún empleado coincide con el término.
      - 503: no se pudo consultar SQL Server (Eikon no disponible).
    """
    termino = q.strip()
    if not termino:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="El término de búsqueda no puede estar vacío.",
        )

    try:
        empleado_raw = await fetch_empleado_by_cedula_o_numero(termino)
    except pyodbc.Error as exc:
        logger.error(f"Error consultando Eikon en búsqueda de empleado: {exc}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="No se pudo consultar la base de empleados. Intentá de nuevo en unos minutos.",
        ) from exc

    if empleado_raw is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No se encontró ningún empleado con esa cédula o número.",
        )

    emp = Empleado.model_validate(empleado_raw)
    return EmpleadoBusqueda(
        cedula=emp.cedula,
        numero_empleado=emp.numero_empleado,
        nombre_display=emp.nombre_display,
        nombre=emp.nombre,
        apellido=emp.apellido,
        cargo=emp.cargo,
        departamento=emp.departamento,
        fecha_ingreso=emp.fecha_ingreso,
    )
