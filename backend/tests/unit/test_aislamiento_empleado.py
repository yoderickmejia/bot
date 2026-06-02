"""Tests de la regla de seguridad de aislamiento por cédula.

Verifica que ejecutar_accion SIEMPRE use cedula_sesion y nunca datos
de Ollama o de otra fuente. Esta es la regla de seguridad inviolable.
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from app.schemas.ollama import (
    AccionAgendarLlamada,
    AccionConsultarDato,
    AccionCrearReclamo,
    DatosAgendarLlamada,
    DatosConsultarDato,
    DatosCrearReclamo,
)
from app.services.accion_executor import ejecutar_accion


class TestAislamientoEmpleado:
    CEDULA_SESION = "11111111"
    CEDULA_OTRA = "99999999"

    async def test_consultar_dato_usa_cedula_sesion(self, mock_db):
        """consultar_dato consulta SQL Server con la cédula de la sesión, sin excepción."""
        accion = AccionConsultarDato(
            accion="consultar_dato", datos=DatosConsultarDato(campo="cargo")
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

    async def test_consultar_dato_campo_no_permitido_no_llama_sqlserver(self, mock_db):
        """Un campo fuera de la whitelist no genera consulta a SQL Server."""
        accion = AccionConsultarDato(
            accion="consultar_dato", datos=DatosConsultarDato(campo="salario_bruto")
        )

        with patch(
            "app.services.accion_executor.fetch_empleado_by_cedula",
            AsyncMock(),
        ) as mock_fetch:
            respuesta = await ejecutar_accion(
                accion, cedula_sesion=self.CEDULA_SESION, db=mock_db
            )

        mock_fetch.assert_not_called()
        assert respuesta  # tiene mensaje de error
        assert any(
            term in respuesta.lower()
            for term in ["no puedo", "campos disponibles", "no permitido", "disponibles son"]
        )

    async def test_crear_reclamo_registra_cedula_sesion(self, mock_db):
        """El reclamo creado tiene la cédula de la sesión, no cualquier otra."""
        accion = AccionCrearReclamo(
            accion="crear_reclamo",
            datos=DatosCrearReclamo(tipo="horas_faltantes", detalle="faltan 8 horas"),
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
        assert solicitud_guardada.tipo == "reclamo_horas"
        assert solicitud_guardada.descripcion == "faltan 8 horas"

    async def test_agendar_llamada_registra_cedula_sesion(self, mock_db):
        """La llamada agendada se asocia a la cédula de la sesión."""
        accion = AccionAgendarLlamada(
            accion="agendar_llamada",
            datos=DatosAgendarLlamada(
                nombre="Juan Pérez", telefono="809-123-4567", hora_preferida="5:00 p.m."
            ),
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
        assert solicitud_guardada.tipo == "llamada"
        # Los datos de la llamada quedan en la descripción
        assert "Juan Pérez" in solicitud_guardada.descripcion
        assert "809-123-4567" in solicitud_guardada.descripcion
