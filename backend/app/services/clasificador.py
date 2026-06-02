"""Pre-clasificador determinista de intenciones.

Antes de gastar una llamada (lenta, en CPU) al modelo, intenta resolver el
mensaje por palabras clave. Solo cubre intenciones COMUNES y SIN AMBIGÜEDAD;
ante cualquier duda devuelve None y el mensaje sigue al modelo como siempre.

Diseño conservador: preferimos mandar de más a la IA antes que clasificar mal.
Por eso, ej., "vacaciones" NO entra acá ("no me pagaron las vacaciones" es un
reclamo, no un cálculo) — ese matiz se lo dejamos al modelo.
"""

import unicodedata

from app.schemas.ollama import (
    AccionAyuda,
    AccionCalcularFechaPago,
    AccionConsultarSolicitudes,
    AccionOllama,
    AccionSolicitarDocumento,
)
from app.schemas.ollama import DatosSolicitarDocumento


def _normalizar(texto: str) -> str:
    """Minúsculas, sin tildes y sin espacios sobrantes, para matchear robusto."""
    base = unicodedata.normalize("NFKD", texto.strip().lower())
    return "".join(c for c in base if not unicodedata.combining(c))


# Si aparece alguna de estas señales, NO usamos atajo: son casos con matiz
# (reclamos, multi-paso) que el modelo resuelve mejor.
_SENALES_AMBIGUAS = (
    "reclam",
    "no me pag",
    "descuent",
    "faltan hora",
    "me faltan",
    "no reconozco",
    "llamada",
    "llamar",
    "hablar con",
)

# Mensaje (normalizado) que es exactamente uno de estos → ayuda.
_AYUDA_EXACTO = frozenset({"ayuda", "opciones", "menu", "help", "ayudame"})
# Frases que, si aparecen, también indican pedido de ayuda.
_AYUDA_FRASES = (
    "que puedes hacer",
    "que podes hacer",
    "en que me puedes ayudar",
    "en que me podes ayudar",
    "que puedo hacer",
)

_FECHA_PAGO_FRASES = (
    "cuando me pagan",
    "cuando cobro",
    "cuando pagan",
    "cuando es el pago",
    "fecha de pago",
    "proximo pago",
    "proxima fecha de pago",
    "dia de pago",
)

_SOLICITUDES_FRASES = (
    "mis solicitudes",
    "mis casos",
    "mis reclamos",
    "consultar solicitudes",
    "ver mis solicitudes",
    "estado de mi",
    "estado de mis",
)

# Documentos: ordenado de más específico a más general. La primera frase que
# aparezca en el texto define el tipo_documento.
_DOCUMENTOS_FRASES: tuple[tuple[str, str], ...] = (
    ("certificacion de ingresos", "certificacion_ingresos"),
    ("certificacion de ingreso", "certificacion_ingresos"),
    ("carta de trabajo", "carta_trabajo"),
    ("carta laboral", "carta_trabajo"),
    ("carta de empleo", "carta_trabajo"),
    ("constancia laboral", "constancia_laboral"),
    ("constancia de trabajo", "constancia_laboral"),
    ("constancia de empleo", "constancia_laboral"),
    ("volante de pago", "volante_pago"),
    ("volante de mi pago", "volante_pago"),
    ("recibo de pago", "volante_pago"),
    ("comprobante de pago", "volante_pago"),
    ("desglose de pago", "volante_pago"),
    ("desglose de mi pago", "volante_pago"),
    ("volante", "volante_pago"),
)


def clasificar_rapido(texto: str) -> AccionOllama | None:
    """Devuelve una acción si el mensaje matchea una intención clara, o None.

    None significa "no estoy seguro, que lo resuelva el modelo".
    """
    norm = _normalizar(texto)
    if not norm:
        return None

    # Cualquier señal ambigua → directo al modelo (no arriesgamos un atajo).
    if any(s in norm for s in _SENALES_AMBIGUAS):
        return None

    # Ayuda
    if norm in _AYUDA_EXACTO or any(f in norm for f in _AYUDA_FRASES):
        return AccionAyuda(accion="ayuda")

    # Fecha de pago
    if any(f in norm for f in _FECHA_PAGO_FRASES):
        return AccionCalcularFechaPago(accion="calcular_fecha_pago")

    # Consultar solicitudes / casos
    if any(f in norm for f in _SOLICITUDES_FRASES):
        return AccionConsultarSolicitudes(accion="consultar_solicitudes")

    # Documentos (primer match gana, por orden de especificidad)
    for frase, tipo in _DOCUMENTOS_FRASES:
        if frase in norm:
            return AccionSolicitarDocumento(
                accion="solicitar_documento",
                datos=DatosSolicitarDocumento(
                    tipo_documento=tipo,  # type: ignore[arg-type]
                    detalle=texto.strip() or None,
                ),
            )

    return None
