"""Tests del FSM de autenticación en 3 pasos.

Verifica:
- Cada transición de estado del FSM
- Manejo de credenciales incorrectas
- Reset defensivo ante paso desconocido
"""
import pytest
from unittest.mock import AsyncMock, patch

from app.services.autenticacion import ResultadoAuth, procesar_paso_autenticacion


class TestFSMAutenticacion:
    async def test_saludo_envia_bienvenida_y_avanza(self, mock_db, sesion_saludo):
        """Desde 'saludo', cualquier mensaje dispara el saludo y avanza a 'esperando_cedula'."""
        resultado = await procesar_paso_autenticacion(mock_db, sesion_saludo, "hola")

        assert isinstance(resultado, ResultadoAuth)
        assert resultado.autenticado is False
        assert resultado.empleado is None
        assert len(resultado.mensaje_respuesta) > 0
        assert sesion_saludo.paso == "esperando_cedula"
        mock_db.flush.assert_called()

    async def test_saludo_ignora_contenido_mensaje(self, mock_db, sesion_saludo):
        """El contenido del primer mensaje no importa — siempre responde con saludo."""
        resultado = await procesar_paso_autenticacion(mock_db, sesion_saludo, "quiero saber mi salario")
        assert sesion_saludo.paso == "esperando_cedula"
        assert resultado.autenticado is False

    async def test_esperando_cedula_guarda_y_avanza(self, mock_db, sesion_esperando_cedula):
        """Mensaje en 'esperando_cedula' guarda la cédula y avanza a 'esperando_numero'."""
        resultado = await procesar_paso_autenticacion(mock_db, sesion_esperando_cedula, "12345678")

        assert sesion_esperando_cedula.paso == "esperando_numero"
        assert sesion_esperando_cedula.paso_temporal.get("cedula") == "12345678"
        assert resultado.autenticado is False
        mock_db.flush.assert_called()

    async def test_esperando_cedula_vacia_no_avanza(self, mock_db, sesion_esperando_cedula):
        """Cédula vacía o solo espacios no avanza el FSM."""
        resultado = await procesar_paso_autenticacion(mock_db, sesion_esperando_cedula, "   ")

        assert sesion_esperando_cedula.paso == "esperando_cedula"
        assert resultado.autenticado is False

    async def test_esperando_numero_credenciales_correctas(self, mock_db, sesion_esperando_numero):
        """Credenciales válidas completan la autenticación."""
        empleado_data = {
            "cedula": "12345678",
            "numero_empleado": "EMP001",
            "nombre": "Juan",
            "apellido": "Pérez",
        }

        with patch(
            "app.services.autenticacion.fetch_empleado_by_cedula_and_numero",
            AsyncMock(return_value=empleado_data),
        ), patch(
            "app.services.autenticacion.marcar_autenticado",
            AsyncMock(),
        ) as mock_marcar:
            resultado = await procesar_paso_autenticacion(mock_db, sesion_esperando_numero, "EMP001")

        assert resultado.autenticado is True
        assert resultado.empleado is not None
        assert resultado.empleado.cedula == "12345678"
        # Verificar que se llamó marcar_autenticado con la cédula correcta
        mock_marcar.assert_called_once_with(mock_db, sesion_esperando_numero, "12345678")

    async def test_esperando_numero_credenciales_incorrectas(self, mock_db, sesion_esperando_numero):
        """Credenciales inválidas reinician a 'esperando_cedula' y limpian paso_temporal."""
        with patch(
            "app.services.autenticacion.fetch_empleado_by_cedula_and_numero",
            AsyncMock(return_value=None),
        ):
            resultado = await procesar_paso_autenticacion(mock_db, sesion_esperando_numero, "EMP_INCORRECTO")

        assert resultado.autenticado is False
        assert sesion_esperando_numero.paso == "esperando_cedula"
        assert sesion_esperando_numero.paso_temporal == {}
        mock_db.flush.assert_called()

    async def test_paso_desconocido_hace_reset_defensivo(self, mock_db, sesion_saludo):
        """Un paso desconocido resetea a 'saludo' sin lanzar excepción."""
        sesion_saludo.paso = "paso_que_no_existe"

        resultado = await procesar_paso_autenticacion(mock_db, sesion_saludo, "mensaje")

        assert sesion_saludo.paso == "saludo"
        assert resultado.autenticado is False
        assert len(resultado.mensaje_respuesta) > 0

    async def test_esperando_numero_sin_cedula_en_temporal_reinicia(self, mock_db, sesion_esperando_numero):
        """Si paso_temporal no tiene 'cedula', reinicia el flujo."""
        sesion_esperando_numero.paso_temporal = {}  # cédula no guardada

        resultado = await procesar_paso_autenticacion(mock_db, sesion_esperando_numero, "EMP001")

        assert resultado.autenticado is False
        assert sesion_esperando_numero.paso == "esperando_cedula"
