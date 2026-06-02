from unittest.mock import AsyncMock, patch

from app.models.sesion import Sesion
from app.services.autenticacion import procesar_paso_autenticacion

EMPLEADO_RAW = {
    "cedula": "001-1234567-8",
    "numero_empleado": "EMP001",
    "nombre": "Juan",
    "apellido": "Pérez",
    "cargo": "Analista",
    "departamento": "IT",
}


class TestFSMAutenticacion:
    """Tests del FSM de autenticación (solo cédula)."""

    async def test_saludo_responde_bienvenida_y_avanza(
        self, sesion_saludo: Sesion, mock_db: AsyncMock
    ):
        resultado = await procesar_paso_autenticacion(mock_db, sesion_saludo, "Hola")
        assert sesion_saludo.paso == "esperando_cedula"
        assert "cédula" in resultado.mensaje_respuesta.lower()

    async def test_cedula_valida_autentica_y_va_al_menu(
        self, sesion_esperando_cedula: Sesion, mock_db: AsyncMock
    ):
        with patch(
            "app.services.autenticacion.fetch_empleado_by_cedula",
            new=AsyncMock(return_value=EMPLEADO_RAW),
        ), patch(
            "app.services.autenticacion.marcar_autenticado",
            new=AsyncMock(),
        ):
            resultado = await procesar_paso_autenticacion(
                mock_db, sesion_esperando_cedula, "001-1234567-8"
            )
        assert resultado.autenticado is True
        assert resultado.empleado is not None
        # Tras autenticar, la sesión queda lista en el menú principal.
        assert sesion_esperando_cedula.paso == "menu_principal"

    async def test_cedula_invalida_vuelve_a_pedir(
        self, sesion_esperando_cedula: Sesion, mock_db: AsyncMock
    ):
        with patch(
            "app.services.autenticacion.fetch_empleado_by_cedula",
            new=AsyncMock(return_value=None),
        ):
            resultado = await procesar_paso_autenticacion(
                mock_db, sesion_esperando_cedula, "00000000"
            )
        assert resultado.autenticado is False
        assert sesion_esperando_cedula.paso == "esperando_cedula"
        assert "cédula" in resultado.mensaje_respuesta.lower()

    async def test_cedula_vacia_vuelve_a_pedir(
        self, sesion_esperando_cedula: Sesion, mock_db: AsyncMock
    ):
        resultado = await procesar_paso_autenticacion(
            mock_db, sesion_esperando_cedula, "   "
        )
        assert resultado.autenticado is False
        assert "cédula" in resultado.mensaje_respuesta.lower()
