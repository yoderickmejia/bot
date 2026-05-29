from typing import Annotated, Any, Literal
from pydantic import BaseModel, Field


# ── Payloads de datos para cada acción ──────────────────────────────────────


class DatosResponder(BaseModel):
    """Datos para la acción responder: envío directo de texto al empleado."""

    mensaje: str


class DatosConsultarBD(BaseModel):
    """Datos para consultar un campo del empleado en SQL Server."""

    campo: str = Field(
        description="Campo a consultar: cargo, departamento, fecha_ingreso, email, telefono_whatsapp"
    )


class DatosCrearSolicitud(BaseModel):
    """Datos para crear una solicitud formal de RRHH."""

    tipo: str = Field(description="Tipo: vacaciones, constancia, permiso, certificado, etc.")
    descripcion: str | None = None


class DatosConsultarSolicitudes(BaseModel):
    """Sin datos adicionales: lista las solicitudes del empleado autenticado."""

    pass


class DatosPedirDatos(BaseModel):
    """Datos para solicitar información adicional al empleado."""

    pregunta: str
    campo_esperado: str


class DatosAyuda(BaseModel):
    """Sin datos adicionales: muestra la lista de funciones disponibles."""

    pass


# ── Acciones discriminadas ───────────────────────────────────────────────────


class AccionResponder(BaseModel):
    accion: Literal["responder"]
    datos: DatosResponder


class AccionConsultarBD(BaseModel):
    accion: Literal["consultar_bd"]
    datos: DatosConsultarBD


class AccionCrearSolicitud(BaseModel):
    accion: Literal["crear_solicitud"]
    datos: DatosCrearSolicitud


class AccionConsultarSolicitudes(BaseModel):
    accion: Literal["consultar_solicitudes"]
    datos: DatosConsultarSolicitudes = DatosConsultarSolicitudes()


class AccionPedirDatos(BaseModel):
    accion: Literal["pedir_datos"]
    datos: DatosPedirDatos


class AccionAyuda(BaseModel):
    accion: Literal["ayuda"]
    datos: DatosAyuda = DatosAyuda()


# ── Union discriminada final ─────────────────────────────────────────────────

AccionOllama = Annotated[
    AccionResponder
    | AccionConsultarBD
    | AccionCrearSolicitud
    | AccionConsultarSolicitudes
    | AccionPedirDatos
    | AccionAyuda,
    Field(discriminator="accion"),
]

# Acción de fallback cuando Ollama devuelve JSON inválido
ACCION_FALLBACK = AccionResponder(
    accion="responder",
    datos=DatosResponder(
        mensaje="No pude entender tu mensaje. ¿Podés repetirlo de otra forma?"
    ),
)
