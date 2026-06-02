"""Tests del FSM del menú guiado ("Watchi")."""
from unittest.mock import AsyncMock

import pytest

from app.models.sesion import Sesion
from app.services.menu import procesar_menu


@pytest.fixture
def sesion_menu() -> Sesion:
    """Sesión autenticada parada en el menú principal."""
    s = Sesion()
    s.telefono_whatsapp = "+18095550000"
    s.cedula = "001-1234567-8"
    s.autenticado = True
    s.paso = "menu_principal"
    s.paso_temporal = {}
    return s


async def test_opcion_carta_de_trabajo_crea_caso(sesion_menu, mock_db: AsyncMock):
    resp = await procesar_menu(mock_db, sesion_menu, "1")
    assert "carta de trabajo" in resp.lower()
    assert "24 horas" in resp
    assert "número de caso" in resp.lower()


async def test_opcion_2_abre_submenu_licencia(sesion_menu, mock_db: AsyncMock):
    resp = await procesar_menu(mock_db, sesion_menu, "2")
    assert sesion_menu.paso == "submenu_licencia"
    assert "licencia" in resp.lower()


async def test_submenu_licencia_registra_y_vuelve_al_menu(sesion_menu, mock_db: AsyncMock):
    sesion_menu.paso = "submenu_licencia"
    resp = await procesar_menu(mock_db, sesion_menu, "2")  # fallecimiento
    assert "72 horas" in resp
    assert sesion_menu.paso == "menu_principal"


async def test_opcion_4_abre_submenu_nomina(sesion_menu, mock_db: AsyncMock):
    resp = await procesar_menu(mock_db, sesion_menu, "4")
    assert sesion_menu.paso == "submenu_nomina"


async def test_submenu_nomina_horas_72h(sesion_menu, mock_db: AsyncMock):
    sesion_menu.paso = "submenu_nomina"
    resp = await procesar_menu(mock_db, sesion_menu, "1")
    assert "horas faltantes" in resp.lower()
    assert "72 horas" in resp
    assert sesion_menu.paso == "menu_principal"


async def test_opcion_5_fechas_de_pago_estatica(sesion_menu, mock_db: AsyncMock):
    resp = await procesar_menu(mock_db, sesion_menu, "5")
    assert "fechas de pago" in resp.lower()
    assert sesion_menu.paso == "menu_principal"


async def test_opcion_7_prestamo_5_dias(sesion_menu, mock_db: AsyncMock):
    resp = await procesar_menu(mock_db, sesion_menu, "7")
    assert "préstamo" in resp.lower()
    assert "5 días laborables" in resp


async def test_opcion_8_pide_telefono_y_agenda(sesion_menu, mock_db: AsyncMock):
    resp = await procesar_menu(mock_db, sesion_menu, "8")
    assert sesion_menu.paso == "agendar_llamada_telefono"
    assert "número de contacto" in resp.lower()

    resp2 = await procesar_menu(mock_db, sesion_menu, "809-555-1234")
    assert "809-555-1234" in resp2
    assert sesion_menu.paso == "menu_principal"


async def test_telefono_invalido_repregunta(sesion_menu, mock_db: AsyncMock):
    sesion_menu.paso = "agendar_llamada_telefono"
    resp = await procesar_menu(mock_db, sesion_menu, "abc")
    assert "válido" in resp.lower()
    assert sesion_menu.paso == "agendar_llamada_telefono"


async def test_opcion_invalida_remuestra_menu(sesion_menu, mock_db: AsyncMock):
    resp = await procesar_menu(mock_db, sesion_menu, "99")
    assert "no válida" in resp.lower()


async def test_texto_libre_delega_a_ia(sesion_menu, mock_db: AsyncMock):
    # Texto que no es un número → None (el webhook lo manda a la IA).
    resp = await procesar_menu(mock_db, sesion_menu, "necesito algo raro")
    assert resp is None


async def test_palabra_menu_remuestra_opciones(sesion_menu, mock_db: AsyncMock):
    resp = await procesar_menu(mock_db, sesion_menu, "menu")
    assert "carta de trabajo" in resp.lower()
