"""FSM del menú guiado post-autenticación ("Watchi").

Una vez verificada la identidad, el usuario navega un menú numérico
determinístico. `procesar_menu` devuelve el texto de respuesta, o `None` cuando
el usuario escribió texto libre en el menú principal: en ese caso el webhook
delega a la IA de respaldo (flujo Ollama).

Estados (sesion.paso):
- menu_principal
- submenu_licencia
- submenu_nomina
- agendar_llamada_telefono
"""
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import logger
from app.models.sesion import Sesion
from app.schemas.ollama import AccionConsultarSolicitudes
from app.services import mensajes
from app.services.accion_executor import crear_solicitud, ejecutar_accion

# Opciones del menú principal que crean una solicitud y confirman directamente.
# op → (tipo_bd, descripcion_interna, (descripcion_para_msg, sla))
_OPCIONES_DIRECTAS: dict[str, tuple[str, str, tuple[str, str]]] = {
    "1": (
        "documento_carta_trabajo",
        "Carta de trabajo (solicitada vía menú).",
        ("tu solicitud de carta de trabajo", "24 horas"),
    ),
    "6": (
        "vacaciones",
        "Solicitud de vacaciones (vía menú).",
        ("tu solicitud de vacaciones", "72 horas"),
    ),
    "7": (
        "prestamo",
        "Solicitud de préstamo (vía menú).",
        ("tu solicitud de préstamo", "5 días laborables"),
    ),
    "9": (
        "inclusion_dependiente",
        "Inclusión de dependiente — Seguro Familiar de Salud (vía menú).",
        ("tu solicitud de inclusión de dependiente", "24 horas"),
    ),
}

# Submenú de licencias (opción 2). op → (tipo_bd, descripcion_interna)
_LICENCIAS: dict[str, tuple[str, str]] = {
    "1": ("licencia_nacimiento", "Licencia por nacimiento de hijos."),
    "2": ("licencia_fallecimiento", "Licencia por fallecimiento de familiar."),
    "3": ("licencia_matrimonio", "Licencia por matrimonio."),
    "4": ("licencia_medica", "Licencia médica."),
    "5": ("accidente_trabajo", "Accidente de trabajo."),
}

# Submenú de nómina (opción 4). op → (tipo_bd, etiqueta, sla)
_NOMINA: dict[str, tuple[str, str, str]] = {
    "1": ("reclamo_horas", "horas faltantes", "72 horas"),
    "2": ("reclamo_descuento", "descuentos", "24 horas"),
    "3": ("reclamo_vacaciones", "vacaciones no pagadas", "24 horas"),
}

_PALABRAS_MENU = frozenset({"menu", "menú", "opciones", "ayuda"})


def _opcion(texto: str) -> str | None:
    """Devuelve el número de opción si el texto es exactamente un número, o None."""
    t = texto.strip()
    return t if t.isdigit() else None


async def procesar_menu(db: AsyncSession, sesion: Sesion, mensaje: str) -> str | None:
    """Procesa un mensaje de un usuario autenticado según el estado del menú.

    Devuelve el texto de respuesta, o None si el usuario escribió texto libre en
    el menú principal (el webhook lo deriva a la IA de respaldo).
    """
    paso = sesion.paso
    logger.debug(
        f"FSM menú | telefono={sesion.telefono_whatsapp} | paso={paso} | "
        f"msg_preview={mensaje[:30]!r}"
    )

    if paso == "submenu_licencia":
        return await _submenu_licencia(db, sesion, mensaje)
    if paso == "submenu_nomina":
        return await _submenu_nomina(db, sesion, mensaje)
    if paso == "agendar_llamada_telefono":
        return await _agendar_telefono(db, sesion, mensaje)

    # menu_principal (y cualquier estado autenticado heredado, ej. 'autenticado')
    return await _menu_principal(db, sesion, mensaje)


async def _menu_principal(db: AsyncSession, sesion: Sesion, mensaje: str) -> str | None:
    texto = mensaje.strip()

    if texto.lower() in _PALABRAS_MENU:
        return mensajes.MENU_PRINCIPAL

    op = _opcion(texto)
    if op is None:
        # Texto libre → el webhook lo deriva a la IA de respaldo.
        return None

    # Opciones que crean solicitud y confirman directo.
    if op in _OPCIONES_DIRECTAS:
        tipo, desc_interna, (desc_msg, sla) = _OPCIONES_DIRECTAS[op]
        _, caso = await crear_solicitud(db, sesion.cedula, tipo, desc_interna)
        return mensajes.confirmacion(desc_msg, caso, sla)

    if op == "2":
        sesion.paso = "submenu_licencia"
        await db.flush()
        return mensajes.SUBMENU_LICENCIA

    if op == "3":
        # Seguimiento por cédula: lista los casos del empleado autenticado.
        return await ejecutar_accion(
            AccionConsultarSolicitudes(accion="consultar_solicitudes"),
            sesion.cedula,
            db,
        )

    if op == "4":
        sesion.paso = "submenu_nomina"
        await db.flush()
        return mensajes.SUBMENU_NOMINA

    if op == "5":
        return mensajes.FECHAS_DE_PAGO

    if op == "8":
        sesion.paso = "agendar_llamada_telefono"
        await db.flush()
        return mensajes.PEDIR_TELEFONO

    if op == "10":
        return mensajes.OTRO_SERVICIO

    return mensajes.OPCION_INVALIDA


async def _submenu_licencia(db: AsyncSession, sesion: Sesion, mensaje: str) -> str:
    op = _opcion(mensaje)
    if op not in _LICENCIAS:
        return mensajes.SUBMENU_LICENCIA_INVALIDA

    tipo, desc = _LICENCIAS[op]
    _, caso = await crear_solicitud(db, sesion.cedula, tipo, desc)
    sesion.paso = "menu_principal"
    await db.flush()
    return mensajes.confirmacion_licencia(caso)


async def _submenu_nomina(db: AsyncSession, sesion: Sesion, mensaje: str) -> str:
    op = _opcion(mensaje)
    if op not in _NOMINA:
        return mensajes.SUBMENU_NOMINA_INVALIDA

    tipo, etiqueta, sla = _NOMINA[op]
    _, caso = await crear_solicitud(db, sesion.cedula, tipo, f"Reclamo de {etiqueta}.")
    sesion.paso = "menu_principal"
    await db.flush()
    return mensajes.confirmacion(f"tu reclamo de {etiqueta}", caso, sla)


async def _agendar_telefono(db: AsyncSession, sesion: Sesion, mensaje: str) -> str:
    telefono = mensaje.strip()
    # Validación mínima: al menos 7 dígitos entre los caracteres.
    if sum(c.isdigit() for c in telefono) < 7:
        return "Por favor indícanos un número de contacto válido (solo dígitos):"

    _, caso = await crear_solicitud(
        db, sesion.cedula, "llamada", f"Teléfono de contacto: {telefono}"
    )
    sesion.paso = "menu_principal"
    await db.flush()
    return mensajes.confirmacion_llamada(telefono, caso)
