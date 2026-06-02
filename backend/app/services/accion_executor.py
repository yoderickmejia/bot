from datetime import date, datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.caso import generar_numero_caso_unico
from app.core.logging import logger
from app.db.sqlserver import fetch_empleado_by_cedula
from app.models.solicitud import Solicitud
from app.schemas.empleado import Empleado
from app.schemas.ollama import (
    AccionAgendarLlamada,
    AccionAyuda,
    AccionCalcularFechaPago,
    AccionCalcularVacaciones,
    AccionConsultarDato,
    AccionConsultarSolicitudes,
    AccionCrearReclamo,
    AccionOllama,
    AccionPedirDatos,
    AccionResponder,
    AccionSolicitarDocumento,
)

_MSG_AYUDA = (
    "Esto es lo que puedo hacer 👇\n\n"
    "📄 *DOCUMENTOS* (registro la solicitud y RRHH te lo hace llegar):\n"
    "• Carta de trabajo\n"
    "• Volante / recibo de pago\n"
    "• Certificación de ingresos\n"
    "• Constancia laboral\n"
    "• Otro documento\n\n"
    "🧮 *CÁLCULOS* (te respondo al momento):\n"
    "• Fecha de pago\n"
    "• Días de vacaciones\n\n"
    "📌 *OTROS*:\n"
    "• Reclamos de nómina (horas faltantes, descuentos, vacaciones no pagadas)\n"
    "• Licencias (nacimiento, fallecimiento, matrimonio)\n"
    "• Agendar llamada con Experiencia al Colaborador\n\n"
    "Escribime con tus propias palabras lo que necesitás.\n"
    "Escribí *Adiós* para cerrar la sesión y empezar de nuevo."
)

# Mapeo: campo solicitado por Ollama → (atributo en Empleado, etiqueta para el usuario)
_CAMPOS_BD: dict[str, tuple[str, str]] = {
    "cargo": ("cargo", "tu cargo"),
    "departamento": ("departamento", "tu departamento"),
    "fecha_ingreso": ("fecha_ingreso", "tu fecha de ingreso"),
    "email": ("email", "tu email corporativo"),
    "numero_empleado": ("numero_empleado", "tu número de empleado"),
}

# Mapeo: tipo de reclamo (de Ollama) → (tipo en BD, etiqueta legible, mensaje de confirmación)
_RECLAMOS: dict[str, tuple[str, str, str]] = {
    "horas_faltantes": (
        "reclamo_horas",
        "horas faltantes",
        "El equipo de nómina revisará el caso y te contactará en un máximo de 48 horas.",
    ),
    "descuento": (
        "reclamo_descuento",
        "descuento no reconocido",
        "El equipo validará la información y te dará respuesta a la brevedad.",
    ),
    "vacaciones_no_pagadas": (
        "reclamo_vacaciones",
        "vacaciones no pagadas",
        "El equipo revisará el pago de tus vacaciones y te dará respuesta a la brevedad.",
    ),
}

# Etiquetas legibles para listar reclamos/llamadas en consultar_solicitudes
_ETIQUETAS_TIPO: dict[str, str] = {
    "reclamo_horas": "Reclamo de horas faltantes",
    "reclamo_descuento": "Reclamo de descuento",
    "reclamo_vacaciones": "Reclamo de vacaciones",
    "llamada": "Llamada agendada",
    "vacaciones": "Solicitud de vacaciones",
    "prestamo": "Solicitud de préstamo",
    "inclusion_dependiente": "Inclusión de dependiente",
    "licencia_nacimiento": "Licencia por nacimiento",
    "licencia_fallecimiento": "Licencia por fallecimiento",
    "licencia_matrimonio": "Licencia por matrimonio",
    "licencia_medica": "Licencia médica",
    "accidente_trabajo": "Accidente de trabajo",
    "documento_volante_pago": "Solicitud de volante de pago",
    "documento_carta_trabajo": "Solicitud de carta de trabajo",
    "documento_certificacion_ingresos": "Solicitud de certificación de ingresos",
    "documento_constancia_laboral": "Solicitud de constancia laboral",
    "documento_otro": "Solicitud de documento",
}

# Mapeo del tipo de documento (Ollama) → (tipo BD, etiqueta legible para WhatsApp)
_DOCUMENTOS: dict[str, tuple[str, str]] = {
    "volante_pago": ("documento_volante_pago", "volante de pago"),
    "carta_trabajo": ("documento_carta_trabajo", "carta de trabajo"),
    "certificacion_ingresos": (
        "documento_certificacion_ingresos",
        "certificación de ingresos",
    ),
    "constancia_laboral": ("documento_constancia_laboral", "constancia laboral"),
    "otro": ("documento_otro", "documento"),
}


async def crear_solicitud(
    db: AsyncSession,
    cedula: str,
    tipo: str,
    descripcion: str | None,
) -> tuple[Solicitud, str]:
    """Crea una solicitud con un número de caso corto único y la persiste.

    Devuelve la solicitud y su número de caso. Centraliza la creación para que
    tanto el flujo de menú como el de IA generen siempre el numero_caso.

    SEGURIDAD: la cédula debe provenir siempre de la sesión autenticada.
    """
    numero_caso = await generar_numero_caso_unico(db)
    solicitud = Solicitud(
        numero_caso=numero_caso,
        cedula=cedula,
        tipo=tipo,
        descripcion=descripcion,
    )
    db.add(solicitud)
    await db.flush()
    logger.info(
        f"Solicitud creada | cedula={cedula[:4]}**** | tipo={tipo} | "
        f"caso={numero_caso} | id={solicitud.id}"
    )
    return solicitud, numero_caso


async def ejecutar_accion(
    accion: AccionOllama,
    cedula_sesion: str,
    db: AsyncSession,
) -> str:
    """Ejecuta la acción validada de Ollama y retorna el texto de respuesta al vigilante.

    SEGURIDAD: cedula_sesion siempre proviene de la sesión autenticada en PostgreSQL.
    Nunca usar cédulas que vengan del payload de Ollama (riesgo de prompt injection).

    Args:
        accion: AccionOllama ya validada con Pydantic.
        cedula_sesion: Cédula del vigilante autenticado (de la sesión, no de Ollama).
        db: AsyncSession de PostgreSQL para operaciones de escritura/lectura.

    Returns:
        Texto que se enviará al vigilante por WhatsApp.
    """
    match accion:
        case AccionResponder():
            return accion.datos.mensaje

        case AccionConsultarDato():
            return await _consultar_dato(accion.datos.campo, cedula_sesion)

        case AccionCalcularVacaciones():
            return await _calcular_vacaciones(cedula_sesion)

        case AccionCalcularFechaPago():
            return _calcular_fecha_pago()

        case AccionCrearReclamo():
            return await _crear_reclamo(
                db=db,
                cedula=cedula_sesion,
                tipo_reclamo=accion.datos.tipo,
                detalle=accion.datos.detalle,
            )

        case AccionSolicitarDocumento():
            return await _solicitar_documento(
                db=db,
                cedula=cedula_sesion,
                tipo_documento=accion.datos.tipo_documento,
                detalle=accion.datos.detalle,
            )

        case AccionAgendarLlamada():
            return await _agendar_llamada(
                db=db,
                cedula=cedula_sesion,
                nombre=accion.datos.nombre,
                telefono=accion.datos.telefono,
                hora_preferida=accion.datos.hora_preferida,
            )

        case AccionConsultarSolicitudes():
            return await _consultar_solicitudes(db=db, cedula=cedula_sesion)

        case AccionPedirDatos():
            return accion.datos.pregunta

        case AccionAyuda():
            return _MSG_AYUDA

    # Fallback defensivo (no debería llegar acá si AccionOllama está bien definida)
    logger.error(f"Acción no reconocida en executor | tipo={type(accion).__name__}")
    return "Ocurrió un error procesando tu solicitud. Por favor intentá de nuevo."


# ── Consultas de datos del empleado ──────────────────────────────────────────


async def _consultar_dato(campo: str, cedula: str) -> str:
    """Consulta un campo del vigilante en SQL Server.

    SEGURIDAD: siempre filtra por la cédula de la sesión autenticada.
    Solo expone campos del mapeo _CAMPOS_BD; ignora cualquier campo no listado.
    """
    campo_norm = campo.lower().strip()

    if campo_norm not in _CAMPOS_BD:
        campos_validos = ", ".join(_CAMPOS_BD.keys())
        logger.warning(f"Campo no permitido solicitado por Ollama | campo={campo!r}")
        return (
            f"No puedo consultar ese dato. "
            f"Los campos disponibles son: {campos_validos}."
        )

    empleado = await _fetch_empleado(cedula)
    if empleado is None:
        return "No pude obtener tus datos. Por favor contactá a Recursos Humanos directamente."

    attr_name, etiqueta = _CAMPOS_BD[campo_norm]
    valor = getattr(empleado, attr_name, None)

    if valor is None:
        return f"No tengo ese dato disponible en tu perfil ({etiqueta})."

    if isinstance(valor, date):
        valor = valor.strftime("%d/%m/%Y")

    logger.debug(f"Campo consultado | cedula={cedula[:4]}**** | campo={campo_norm}")
    return f"*{etiqueta.capitalize()}*: {valor}"


# ── Cálculo de vacaciones ────────────────────────────────────────────────────


async def _calcular_vacaciones(cedula: str) -> str:
    """Calcula los días y la fecha de vacaciones del vigilante según su antigüedad.

    - Menos de 5 años: 14 días (para disfrutar y pagar).
    - 5 años o más: 18 días pagados + 14 días de disfrute.
    """
    empleado = await _fetch_empleado(cedula)
    if empleado is None:
        return "No pude obtener tus datos. Por favor contactá a Recursos Humanos directamente."

    if empleado.fecha_ingreso is None:
        return (
            "No tengo registrada tu fecha de ingreso, así que no puedo calcular tus "
            "vacaciones. Por favor contactá a Recursos Humanos para verificarla."
        )

    hoy = _hoy()
    anios = _anios_completos(empleado.fecha_ingreso, hoy)
    proximo = _proximo_aniversario(empleado.fecha_ingreso, hoy)

    if anios >= 5:
        dias = "18 días pagados + 14 días de disfrute (por tener 5 o más años de antigüedad)"
    else:
        dias = "14 días para disfrutar y pagar"

    return (
        f"Según tu fecha de ingreso ({empleado.fecha_ingreso.strftime('%d/%m/%Y')}), "
        f"tenés {anios} año(s) de antigüedad.\n\n"
        f"*Te corresponden:* {dias}.\n"
        f"*Próxima fecha en que cumplís año:* {proximo.strftime('%d/%m/%Y')}.\n\n"
        "Para solicitarlas, ingresá a EIKONweb → \"Solicitud de Vacaciones\". "
        "Deben ser aprobadas por tu supervisor."
    )


# ── Cálculo de fecha de pago ─────────────────────────────────────────────────


def _calcular_fecha_pago() -> str:
    """Calcula la próxima fecha de pago según las reglas de corte.

    - Horas del 29 al 13: se pagan el día 21 del mismo mes.
    - Horas del 14 al 28: se pagan el día 6 del mes siguiente.
    """
    hoy = _hoy()
    fecha, periodo = _proxima_fecha_pago(hoy)
    return (
        f"*Próxima fecha de pago:* {fecha.strftime('%d/%m/%Y')}.\n"
        f"({periodo}.)\n\n"
        "_Recordá:_ las horas del 29 al 13 se pagan el día 21; "
        "las del 14 al 28 se pagan el día 6 del mes siguiente."
    )


# ── Reclamos de nómina ───────────────────────────────────────────────────────


async def _crear_reclamo(
    db: AsyncSession,
    cedula: str,
    tipo_reclamo: str,
    detalle: str | None,
) -> str:
    """Registra un reclamo de nómina en la tabla solicitudes.

    SEGURIDAD: siempre usa la cédula de la sesión autenticada.
    """
    tipo_bd, etiqueta, cierre = _RECLAMOS[tipo_reclamo]

    _, numero_caso = await crear_solicitud(
        db=db,
        cedula=cedula,
        tipo=tipo_bd,
        descripcion=detalle or f"Reclamo de {etiqueta} (sin detalle adicional).",
    )
    return (
        f"Registré tu reclamo de *{etiqueta}*.\n"
        f"Número de caso: *{numero_caso}*\n\n"
        f"{cierre}"
    )


# ── Solicitud de documento (RRHH la gestiona y entrega) ──────────────────────


async def _solicitar_documento(
    db: AsyncSession,
    cedula: str,
    tipo_documento: str,
    detalle: str | None,
) -> str:
    """Registra una solicitud de documento para que RRHH la gestione.

    El bot NO entrega el documento; solo crea la solicitud. Recursos Humanos
    la verá en el panel admin, generará/cargará el documento y se encargará de
    hacerlo llegar al empleado por el canal correspondiente.

    SEGURIDAD: siempre usa la cédula de la sesión autenticada.
    """
    tipo_bd, etiqueta = _DOCUMENTOS[tipo_documento]

    _, numero_caso = await crear_solicitud(
        db=db,
        cedula=cedula,
        tipo=tipo_bd,
        descripcion=detalle or f"Solicitud de {etiqueta}.",
    )
    return (
        f"Registré tu solicitud de *{etiqueta}*.\n"
        f"Número de caso: *{numero_caso}*\n\n"
        "El equipo de Recursos Humanos la procesará y te hará llegar el documento "
        "a la brevedad."
    )


# ── Agendar llamada ──────────────────────────────────────────────────────────


async def _agendar_llamada(
    db: AsyncSession,
    cedula: str,
    nombre: str,
    telefono: str,
    hora_preferida: str,
) -> str:
    """Registra una solicitud de llamada en la tabla solicitudes.

    SEGURIDAD: siempre usa la cédula de la sesión autenticada.
    """
    descripcion = (
        f"Nombre: {nombre} | Teléfono: {telefono} | Hora preferida: {hora_preferida}"
    )
    _, numero_caso = await crear_solicitud(
        db=db, cedula=cedula, tipo="llamada", descripcion=descripcion
    )
    return (
        f"Listo, *{nombre}*. Registré tu solicitud de llamada al {telefono} "
        f"para las {hora_preferida}.\n"
        f"Número de caso: *{numero_caso}*\n\n"
        "El equipo de Experiencia al Colaborador se comunicará contigo en el horario "
        "solicitado (lunes a viernes de 9 a.m. a 5 p.m.)."
    )


# ── Consultar reclamos/llamadas del vigilante ────────────────────────────────


async def _consultar_solicitudes(db: AsyncSession, cedula: str) -> str:
    """Lista los últimos reclamos y llamadas del vigilante.

    SEGURIDAD: siempre filtra por la cédula de la sesión autenticada.
    """
    result = await db.execute(
        select(Solicitud)
        .where(Solicitud.cedula == cedula)
        .order_by(Solicitud.creada_en.desc())
        .limit(5)
    )
    solicitudes = result.scalars().all()

    if not solicitudes:
        return "No tenés reclamos ni llamadas registrados todavía."

    lineas = ["*Tus últimos casos:*"]
    for sol in solicitudes:
        etiqueta = _ETIQUETAS_TIPO.get(sol.tipo, sol.tipo)
        fecha = sol.creada_en.strftime("%d/%m/%Y")
        caso = f" — caso *{sol.numero_caso}*" if sol.numero_caso else ""
        lineas.append(f"• {etiqueta}{caso} — _{sol.estado}_ ({fecha})")

    return "\n".join(lineas)


# ── Helpers ──────────────────────────────────────────────────────────────────


async def _fetch_empleado(cedula: str) -> Empleado | None:
    """Trae el empleado de SQL Server y lo valida, o None si no existe."""
    empleado_raw = await fetch_empleado_by_cedula(cedula)
    if empleado_raw is None:
        logger.error(f"Empleado no encontrado en SQL Server | cedula={cedula[:4]}****")
        return None
    return Empleado.model_validate(empleado_raw)


def _hoy() -> date:
    """Fecha actual (UTC). El pequeño desfase con la hora local de RD no afecta
    los cálculos de vacaciones ni de fecha de pago (granularidad de días)."""
    return datetime.now(timezone.utc).date()


def _anios_completos(desde: date, hasta: date) -> int:
    """Años completos transcurridos entre dos fechas."""
    anios = hasta.year - desde.year
    if (hasta.month, hasta.day) < (desde.month, desde.day):
        anios -= 1
    return max(0, anios)


def _proximo_aniversario(ingreso: date, hoy: date) -> date:
    """Próximo aniversario de la fecha de ingreso a partir de hoy (incluye hoy)."""

    def _en_anio(anio: int) -> date:
        try:
            return ingreso.replace(year=anio)
        except ValueError:  # 29 de febrero en año no bisiesto
            return date(anio, 3, 1)

    candidato = _en_anio(hoy.year)
    if candidato < hoy:
        candidato = _en_anio(hoy.year + 1)
    return candidato


def _proxima_fecha_pago(hoy: date) -> tuple[date, str]:
    """Devuelve la próxima fecha de pago y una descripción del período que cubre."""
    if hoy.day <= 6:
        return hoy.replace(day=6), "cubre las horas trabajadas del 14 al 28 del mes anterior"
    if hoy.day <= 21:
        return hoy.replace(day=21), "cubre las horas trabajadas del 29 al 13"
    # Después del 21: el próximo pago es el día 6 del mes siguiente
    if hoy.month == 12:
        siguiente = date(hoy.year + 1, 1, 6)
    else:
        siguiente = date(hoy.year, hoy.month + 1, 6)
    return siguiente, "cubre las horas trabajadas del 14 al 28"
