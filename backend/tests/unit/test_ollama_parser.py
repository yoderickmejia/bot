"""Tests del parser de JSON de Ollama.

Verifica que _parse_accion maneje correctamente:
- JSON válido para cada una de las 6 acciones
- JSON inválido (retorna ACCION_FALLBACK)
- Texto con JSON embebido (Mistral a veces agrega texto extra)
- Acción desconocida (retorna ACCION_FALLBACK)
- Campos faltantes (retorna ACCION_FALLBACK)
"""
import pytest

from app.schemas.ollama import (
    ACCION_FALLBACK,
    AccionAyuda,
    AccionConsultarBD,
    AccionConsultarSolicitudes,
    AccionCrearSolicitud,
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

    def test_consultar_bd(self):
        raw = '{"accion": "consultar_bd", "datos": {"campo": "cargo"}}'
        result = _parse_accion(raw)
        assert isinstance(result, AccionConsultarBD)
        assert result.datos.campo == "cargo"

    def test_crear_solicitud_con_descripcion(self):
        raw = '{"accion": "crear_solicitud", "datos": {"tipo": "vacaciones", "descripcion": "5 días del 1 al 5 de febrero"}}'
        result = _parse_accion(raw)
        assert isinstance(result, AccionCrearSolicitud)
        assert result.datos.tipo == "vacaciones"
        assert result.datos.descripcion == "5 días del 1 al 5 de febrero"

    def test_crear_solicitud_sin_descripcion(self):
        raw = '{"accion": "crear_solicitud", "datos": {"tipo": "permiso"}}'
        result = _parse_accion(raw)
        assert isinstance(result, AccionCrearSolicitud)
        assert result.datos.descripcion is None

    def test_consultar_solicitudes(self):
        raw = '{"accion": "consultar_solicitudes", "datos": {}}'
        result = _parse_accion(raw)
        assert isinstance(result, AccionConsultarSolicitudes)

    def test_pedir_datos(self):
        raw = '{"accion": "pedir_datos", "datos": {"pregunta": "¿Cuántos días?", "campo_esperado": "cantidad_dias"}}'
        result = _parse_accion(raw)
        assert isinstance(result, AccionPedirDatos)
        assert result.datos.pregunta == "¿Cuántos días?"
        assert result.datos.campo_esperado == "cantidad_dias"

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
        raw = 'Según tu consulta: {"accion": "consultar_bd", "datos": {"campo": "departamento"}} — procesando...'
        result = _parse_accion(raw)
        assert isinstance(result, AccionConsultarBD)
        assert result.datos.campo == "departamento"

    def test_whitespace_alrededor(self):
        raw = '   \n\t{"accion": "ayuda", "datos": {}}\n   '
        result = _parse_accion(raw)
        assert isinstance(result, AccionAyuda)
