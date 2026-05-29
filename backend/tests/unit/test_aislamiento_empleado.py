"""Tests de la regla de seguridad de aislamiento por cédula.

Verifica que ejecutar_accion SIEMPRE use cedula_sesion y nunca datos
de Ollama o de otra fuente. Esta es la regla de seguridad inviolable.
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from app.schemas.ollama import (
    AccionConsultarBD,
    AccionConsultarSolicitudes,
    AccionCrearSolicitud,
    DatosConsultarBD,
    DatosConsultarSolicitudes,
    DatosCrearSolicitud,
)
from app.services.accion_executor import ejecutar_accion


class TestAislamientoEmpleado:
    CEDULA_SESION = "11111111"
    CEDULA_OTRA = "99999999"

    async def test_consultar_bd_usa_cedula_sesion(self, mock_db):
        """consultar_bd consulta SQL Server con la cédula de la sesión, sin excepción."""
        accion = AccionConsultarBD(
            accion="consultar_bd", datos=DatosConsultarBD(campo="cargo")
        )
        empleado_data = {
            "cedula": self.CEDULA_SESION,
            "numero_empleado": "EMP001",
            "nombre": "Maria",
            "apellido": "Lopez",
            "cargo": "Gerente",
        }

        with patch(
            "app.services.accion_executor.fetch_empleado_by_cedula",
            AsyncMock(return_value=empleado_data),
        ) as mock_fetch:
            await ejecutar_accion(accion, cedula_sesion=self.CEDULA_SESION, db=mock_db)

        mock_fetch.assert_called_once_with(self.CEDULA_SESION)

    async def test_consultar_bd_campo_no_permitido_no_llama_sqlserver(self, mock_db):
        """Un campo fuera de la whitelist no genera consulta a SQL Server."""
        accion = AccionConsultarBD(
            accion="consultar_bd", datos=DatosConsultarBD(campo="salario_bruto")
        )

        with patch(
            "app.services.accion_executor.fetch_empleado_by_cedula",
            AsyncMock(),
        ) as mock_fetch:
            respuesta = await ejecutar_accion(accion, cedula_sesion=self.CEDULA_SESION, db=mock_db)

        mock_fetch.assert_not_called()
        assert respuesta  # tiene mensaje de error
        # Verificar que el mensaje indica que el campo no está disponible
        assert any(
            term in respuesta.lower()
            for term in ["no puedo", "campos disponibles", "no permitido", "disponibles son"]
        )

    async def test_crear_solicitud_registra_cedula_sesion(self, mock_db):
        """La solicitud creada tiene la cédula de la sesión, no cualquier otra."""
        accion = AccionCrearSolicitud(
            accion="crear_solicitud",
            datos=DatosCrearSolicitud(tipo="vacaciones", descripcion="5 días"),
        )

        solicitud_guardada = None

        def capturar_add(obj):
            nonlocal solicitud_guardada
            solicitud_guardada = obj

        mock_db.add = MagicMock(side_effect=capturar_add)
        mock_db.flush = AsyncMock()

        await ejecutar_accion(accion, cedula_sesion=self.CEDULA_SESION, db=mock_db)

        assert solicitud_guardada is not None
        assert solicitud_guardada.cedula == self.CEDULA_SESION
        assert solicitud_guardada.cedula != self.CEDULA_OTRA

    async def test_crear_solicitud_tipo_y_descripcion_correctos(self, mock_db):
        """Los datos de la solicitud coinciden con lo que pidió Ollama."""
        accion = AccionCrearSolicitud(
            accion="crear_solicitud",
            datos=DatosCrearSolicitud(tipo="constancia_laboral", descripcion="Para banco"),
        )

        solicitud_guardada = None

        def capturar_add(obj):
            nonlocal solicitud_guardada
            solicitud_guardada = obj

        mock_db.add = MagicMock(side_effect=capturar_add)
        mock_db.flush = AsyncMock()

        await ejecutar_accion(accion, cedula_sesion=self.CEDULA_SESION, db=mock_db)

        assert solicitud_guardada.tipo == "constancia_laboral"
        assert solicitud_guardada.descripcion == "Para banco"
