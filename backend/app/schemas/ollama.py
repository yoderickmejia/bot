from typing import Annotated, Literal
from pydantic import BaseModel, Field


# ── Payloads de datos para cada acción ──────────────────────────────────────


class DatosResponder(BaseModel):
    """Datos para la acción responder: envío directo de texto al vigilante."""

    mensaje: str


class DatosConsultarDato(BaseModel):
    """Datos para consultar un campo del vigilante en SQL Server."""

    campo: str = Field(
        description="Campo a consultar: cargo, departamento, fecha_ingreso, email"
    )


class DatosCalcularVacaciones(BaseModel):
    """Sin datos: calcula días y fecha de vacaciones según antigüedad."""

    pass


class DatosCalcularFechaPago(BaseModel):
    """Sin datos: calcula la próxima fecha de pago según las reglas de corte."""

    pass


class DatosCrearReclamo(BaseModel):
    """Datos para registrar un reclamo de nómina."""

    tipo: Literal["horas_faltantes", "descuento", "vacaciones_no_pagadas"] = Field(
        description="Tipo de reclamo de nómina"
    )
    detalle: str | None = Field(
        default=None,
        description="Detalle del reclamo (para horas: puesto/turno, día y horas faltantes)",
    )


class DatosSolicitarDocumento(BaseModel):
    """Datos para registrar una solicitud de documento que RRHH gestionará manualmente."""

    tipo_documento: Literal[
        "volante_pago",
        "carta_trabajo",
        "certificacion_ingresos",
        "constancia_laboral",
        "otro",
    ] = Field(description="Tipo de documento solicitado por el empleado")
    detalle: str | None = Field(
        default=None,
        description=(
            "Detalle libre del pedido (ej: 'volante de la quincena pasada', "
            "'carta dirigida al banco X', 'período enero 2026'). Opcional."
        ),
    )


class DatosAgendarLlamada(BaseModel):
    """Datos para agendar una llamada con Experiencia al Colaborador."""

    nombre: str
    telefono: str
    hora_preferida: str


class DatosConsultarSolicitudes(BaseModel):
    """Sin datos: lista reclamos y llamadas del vigilante autenticado."""

    pass


class DatosPedirDatos(BaseModel):
    """Datos para solicitar información adicional al vigilante."""

    pregunta: str
    campo_esperado: str


class DatosAyuda(BaseModel):
    """Sin datos: muestra la lista de funciones disponibles."""

    pass


# ── Acciones discriminadas ───────────────────────────────────────────────────


class AccionResponder(BaseModel):
    accion: Literal["responder"]
    datos: DatosResponder


class AccionConsultarDato(BaseModel):
    accion: Literal["consultar_dato"]
    datos: DatosConsultarDato


class AccionCalcularVacaciones(BaseModel):
    accion: Literal["calcular_vacaciones"]
    datos: DatosCalcularVacaciones = DatosCalcularVacaciones()


class AccionCalcularFechaPago(BaseModel):
    accion: Literal["calcular_fecha_pago"]
    datos: DatosCalcularFechaPago = DatosCalcularFechaPago()


class AccionCrearReclamo(BaseModel):
    accion: Literal["crear_reclamo"]
    datos: DatosCrearReclamo


class AccionSolicitarDocumento(BaseModel):
    accion: Literal["solicitar_documento"]
    datos: DatosSolicitarDocumento


class AccionAgendarLlamada(BaseModel):
    accion: Literal["agendar_llamada"]
    datos: DatosAgendarLlamada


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
    | AccionConsultarDato
    | AccionCalcularVacaciones
    | AccionCalcularFechaPago
    | AccionCrearReclamo
    | AccionSolicitarDocumento
    | AccionAgendarLlamada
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
