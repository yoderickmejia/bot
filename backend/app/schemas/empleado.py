import uuid
from datetime import date, datetime
from pydantic import BaseModel, ConfigDict, Field


class EmpleadoBase(BaseModel):
    """Datos del empleado provenientes de SQL Server (vista qa_eikon_k8s.dbo.vfrhma010).

    Campos marcados como opcionales porque el schema real puede variar.
    Los campos cedula y numero_empleado son obligatorios para autenticación.
    """

    cedula: str
    numero_empleado: str
    nombre: str | None = None
    apellido: str | None = None
    nombre_completo: str | None = None
    email: str | None = None
    telefono_whatsapp: str | None = None
    cargo: str | None = None
    departamento: str | None = None
    fecha_ingreso: date | None = None

    model_config = ConfigDict(populate_by_name=True, from_attributes=False)

    @property
    def nombre_display(self) -> str:
        """Nombre para mostrar en mensajes del bot."""
        if self.nombre_completo:
            return self.nombre_completo
        parts = [self.nombre, self.apellido]
        return " ".join(p for p in parts if p) or self.cedula


class Empleado(EmpleadoBase):
    """Schema completo del empleado. Se construye desde el dict retornado por pyodbc."""

    pass


class EmpleadoPublico(BaseModel):
    """Versión reducida del empleado para incluir en respuestas API (sin datos sensibles)."""

    cedula: str
    nombre_display: str
    cargo: str | None = None
    departamento: str | None = None


class EmpleadoBusqueda(BaseModel):
    """Respuesta del endpoint admin de búsqueda de empleados (por cédula o número)."""

    cedula: str
    numero_empleado: str
    nombre_display: str
    nombre: str | None = None
    apellido: str | None = None
    cargo: str | None = None
    departamento: str | None = None
    fecha_ingreso: date | None = None
