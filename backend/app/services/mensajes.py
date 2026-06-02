"""Textos del flujo guiado de WhatsApp ("Watchi").

Centraliza todos los mensajes del bot para que el copy se edite en un solo
lugar. El nombre del asistente se interpola desde settings.asistente_nombre
(parametrizable porque el nombre final está pendiente de aprobación).
"""
from app.config import settings

NOMBRE = settings.asistente_nombre

# ── Autenticación (solo cédula) ──────────────────────────────────────────────

BIENVENIDA = (
    f"¡Hola! Soy *{NOMBRE}*, tu Oficial Virtual de Dominican Watchman.\n"
    f"Pregúntale al {NOMBRE} lo que necesites.\n\n"
    "Para poder ayudarte primero necesito verificar tu identidad.\n"
    "Por favor ingresa tu número de cédula:"
)

PEDIR_CEDULA = "Por favor ingresa tu número de cédula:"

CREDENCIALES_INVALIDAS = (
    "No pude verificar tu identidad con esa cédula.\n"
    "Por favor ingresa nuevamente tu número de cédula:"
)


def autenticado(nombre_empleado: str) -> str:
    """Mensaje de identidad verificada seguido del menú principal."""
    return f"Identidad verificada. Bienvenido/a, {nombre_empleado}.\n\n{MENU_PRINCIPAL}"


# ── Menú principal ───────────────────────────────────────────────────────────

MENU_PRINCIPAL = (
    "Por favor indícanos el motivo de tu contacto marcando el número que corresponda:\n\n"
    "1️⃣ Carta de trabajo\n"
    "2️⃣ Reportar licencia (nacimiento, fallecimiento, matrimonio, enfermedad común, accidente laboral)\n"
    "3️⃣ Seguimiento a licencia reportada\n"
    "4️⃣ Nómina: horas faltantes, descuentos, vacaciones no pagadas, volantes de pago\n"
    "5️⃣ Fechas de pago\n"
    "6️⃣ Solicitar vacaciones\n"
    "7️⃣ Solicitar préstamo\n"
    "8️⃣ Agendar llamada con Experiencia al Colaborador\n"
    "9️⃣ Inclusión de dependiente — Seguro Familiar de Salud\n"
    "🔟 Otro servicio\n\n"
    "Escribe *Adiós* para cerrar la sesión."
)

OPCION_INVALIDA = (
    "Opción no válida. Por favor responde con el número de una de las opciones del menú.\n\n"
    f"{MENU_PRINCIPAL}"
)

# ── Submenú licencia (opción 2) ──────────────────────────────────────────────

SUBMENU_LICENCIA = (
    "¿Qué tipo de licencia deseas reportar?\n\n"
    "1️⃣ Licencia por nacimiento de hijos\n"
    "2️⃣ Licencia por fallecimiento de familiar\n"
    "3️⃣ Licencia por matrimonio\n"
    "4️⃣ Licencia médica\n"
    "5️⃣ Accidente de trabajo"
)

SUBMENU_LICENCIA_INVALIDA = (
    "Opción no válida.\n\n" + SUBMENU_LICENCIA
)

# ── Submenú nómina (opción 4) ────────────────────────────────────────────────

SUBMENU_NOMINA = (
    "Elige la opción que deseas consultar:\n\n"
    "1️⃣ Horas faltantes (tiempo de respuesta: 72 horas)\n"
    "2️⃣ Descuentos (tiempo de respuesta: 24 horas)\n"
    "3️⃣ Vacaciones no pagadas (tiempo de respuesta: 24 horas)"
)

SUBMENU_NOMINA_INVALIDA = (
    "Opción no válida.\n\n" + SUBMENU_NOMINA
)

# ── Fechas de pago (opción 5, respuesta estática) ────────────────────────────

FECHAS_DE_PAGO = (
    "*Fechas de pago* 📅\n\n"
    "*1ra. quincena*\n"
    "• Corte: 29 al 13 de cada mes\n"
    "• Pago: 21 de cada mes\n\n"
    "*2da. quincena*\n"
    "• Corte: 14 al 28 de cada mes\n"
    "• Pago: 6 de cada mes"
)

# ── Agendar llamada (opción 8) ───────────────────────────────────────────────

PEDIR_TELEFONO = (
    "Con gusto agendamos tu llamada con Experiencia al Colaborador.\n"
    "Por favor indícanos tu número de contacto:"
)

# ── Otro servicio (opción 10) ────────────────────────────────────────────────

OTRO_SERVICIO = (
    "Escríbeme con tus propias palabras qué necesitas y haré lo posible por ayudarte."
)

# ── Despedida ────────────────────────────────────────────────────────────────

DESPEDIDA = (
    "Sesión cerrada. Cuando quieras volver a empezar, solo escríbeme. 👋"
)


# ── Confirmaciones con número de caso ────────────────────────────────────────

def confirmacion(descripcion: str, numero_caso: str, sla: str) -> str:
    """Confirmación genérica de un caso registrado.

    Ej: confirmacion("tu solicitud de carta de trabajo", "ab3k9m2p", "24 horas")
    """
    return (
        f"Se ha registrado {descripcion}.\n"
        f"Número de caso: *{numero_caso}*\n\n"
        f"El tiempo de respuesta es de {sla}."
    )


def confirmacion_licencia(numero_caso: str) -> str:
    return (
        "Tu licencia ha sido recibida.\n"
        f"Número de caso: *{numero_caso}*\n\n"
        "El tiempo de respuesta es de 72 horas."
    )


def confirmacion_llamada(telefono: str, numero_caso: str) -> str:
    return (
        f"¡Listo! Registramos tu número de contacto: {telefono}.\n"
        "Un representante de Experiencia al Colaborador te contactará en un plazo "
        "no mayor a 24 horas.\n"
        f"Número de caso: *{numero_caso}*"
    )
