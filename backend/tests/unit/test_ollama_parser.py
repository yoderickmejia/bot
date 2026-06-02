"""Tests del parser de JSON de Ollama.

Verifica que _parse_accion maneje correctamente:
- JSON válido para cada acción del catálogo de Gente Watchman
- JSON inválido (retorna ACCION_FALLBACK)
- Texto con JSON embebido (Mistral a veces agrega texto extra)
- Acción desconocida (retorna ACCION_FALLBACK)
- Campos faltantes (retorna ACCION_FALLBACK)
"""
import pytest

from app.schemas.ollama import (
    ACCION_FALLBACK,
    AccionAgendarLlamada,
    AccionAyuda,
    AccionCalcularFechaPago,
    AccionCalcularVacaciones,
    AccionConsultarDato,
    AccionConsultarSolicitudes,
    AccionCrearReclamo,
    AccionPedirDatos,
    AccionResponder,
)
from app.services.ollama_client import _parse_accion


class TestParseAccionValida:
    def test_responder(self):
        raw = '{"accion": "responder", "datos": {"mensaje": "Hola, ¿en qué puedo ayudarte?"}}'
        result = _parse_accion(raw)
        assert isinstance(result, AccionResponder)
        assert result.datos.mensaje == "Hola, ¿en qué puedo ayudarte?"

    def test_consultar_dato(self):
        raw = '{"accion": "consultar_dato", "datos": {"campo": "cargo"}}'
        result = _parse_accion(raw)
        assert isinstance(result, AccionConsultarDato)
        assert result.datos.campo == "cargo"

    def test_calcular_vacaciones(self):
        raw = '{"accion": "calcular_vacaciones", "datos": {}}'
        result = _parse_accion(raw)
        assert isinstance(result, AccionCalcularVacaciones)

    def test_calcular_fecha_pago(self):
        raw = '{"accion": "calcular_fecha_pago", "datos": {}}'
        result = _parse_accion(raw)
        assert isinstance(result, AccionCalcularFechaPago)

    def test_crear_reclamo_con_detalle(self):
        raw = (
            '{"accion": "crear_reclamo", "datos": {"tipo": "horas_faltantes", '
            '"detalle": "Puesto X turno noche, día 12, faltan 8 horas"}}'
        )
        result = _parse_accion(raw)
        assert isinstance(result, AccionCrearReclamo)
        assert result.datos.tipo == "horas_faltantes"
        assert "8 horas" in result.datos.detalle

    def test_crear_reclamo_sin_detalle(self):
        raw = '{"accion": "crear_reclamo", "datos": {"tipo": "descuento"}}'
        result = _parse_accion(raw)
        assert isinstance(result, AccionCrearReclamo)
        assert result.datos.tipo == "descuento"
        assert result.datos.detalle is None

    def test_crear_reclamo_tipo_invalido_es_fallback(self):
        """Un tipo de reclamo fuera del Literal debe ir a fallback."""
        raw = '{"accion": "crear_reclamo", "datos": {"tipo": "otra_cosa"}}'
        result = _parse_accion(raw)
        assert result == ACCION_FALLBACK

    def test_agendar_llamada(self):
        raw = (
            '{"accion": "agendar_llamada", "datos": {"nombre": "Juan Pérez", '
            '"telefono": "809-123-4567", "hora_preferida": "5:00 p.m."}}'
        )
        result = _parse_accion(raw)
        assert isinstance(result, AccionAgendarLlamada)
        assert result.datos.nombre == "Juan Pérez"
        assert result.datos.telefono == "809-123-4567"
        assert result.datos.hora_preferida == "5:00 p.m."

    def test_agendar_llamada_falta_campo_es_fallback(self):
        """agendar_llamada requiere nombre, telefono y hora_preferida."""
        raw = '{"accion": "agendar_llamada", "datos": {"nombre": "Juan"}}'
        result = _parse_accion(raw)
        assert result == ACCION_FALLBACK

    def test_consultar_solicitudes(self):
        raw = '{"accion": "consultar_solicitudes", "datos": {}}'
        result = _parse_accion(raw)
        assert isinstance(result, AccionConsultarSolicitudes)

    def test_pedir_datos(self):
        raw = '{"accion": "pedir_datos", "datos": {"pregunta": "¿Cuántas horas?", "campo_esperado": "horas"}}'
        result = _parse_accion(raw)
        assert isinstance(result, AccionPedirDatos)
        assert result.datos.pregunta == "¿Cuántas horas?"
        assert result.datos.campo_esperado == "horas"

    def test_ayuda(self):
        raw = '{"accion": "ayuda", "datos": {}}'
        result = _parse_accion(raw)
        assert isinstance(result, AccionAyuda)


class TestParseAccionFallback:
    def test_json_invalido(self):
        raw = "esto no es JSON"
        result = _parse_accion(raw)
        assert result == ACCION_FALLBACK

    def test_string_vacio(self):
        result = _parse_accion("")
        assert result == ACCION_FALLBACK

    def test_accion_desconocida(self):
        raw = '{"accion": "accion_no_existe", "datos": {}}'
        result = _parse_accion(raw)
        assert result == ACCION_FALLBACK

    def test_falta_campo_datos(self):
        """responder requiere datos.mensaje — sin él debe fallar."""
        raw = '{"accion": "responder", "datos": {}}'
        result = _parse_accion(raw)
        assert result == ACCION_FALLBACK

    def test_falta_campo_accion(self):
        raw = '{"datos": {"mensaje": "hola"}}'
        result = _parse_accion(raw)
        assert result == ACCION_FALLBACK

    def test_json_array_en_lugar_de_objeto(self):
        # El parser intenta parsear el raw directamente: json.loads de un array
        # no es un dict, por lo que falla en _validate_accion (ValueError).
        # El intento 2 extrae el primer {...} encontrado dentro del array,
        # que sí es un objeto válido — el parser lo acepta como AccionResponder.
        # Este es el comportamiento documentado: si hay JSON embebido se extrae.
        raw = '[{"accion": "responder", "datos": {"mensaje": "hola"}}]'
        result = _parse_accion(raw)
        # El extractor de JSON embebido encuentra el objeto dentro del array
        assert isinstance(result, AccionResponder)
        assert result.datos.mensaje == "hola"

    def test_solo_llaves_vacias(self):
        raw = "{}"
        result = _parse_accion(raw)
        assert result == ACCION_FALLBACK


class TestParseAccionJsonEmbebido:
    def test_texto_antes_del_json(self):
        """Mistral a veces antepone texto explicativo."""
        raw = 'Aquí está mi respuesta: {"accion": "responder", "datos": {"mensaje": "Hola"}}'
        result = _parse_accion(raw)
        assert isinstance(result, AccionResponder)
        assert result.datos.mensaje == "Hola"

    def test_texto_despues_del_json(self):
        raw = '{"accion": "ayuda", "datos": {}} Espero que esto ayude.'
        result = _parse_accion(raw)
        assert isinstance(result, AccionAyuda)

    def test_texto_antes_y_despues(self):
        raw = 'Según tu consulta: {"accion": "consultar_dato", "datos": {"campo": "departamento"}} — procesando...'
        result = _parse_accion(raw)
        assert isinstance(result, AccionConsultarDato)
        assert result.datos.campo == "departamento"

    def test_whitespace_alrededor(self):
        raw = '   \n\t{"accion": "ayuda", "datos": {}}\n   '
        result = _parse_accion(raw)
        assert isinstance(result, AccionAyuda)
