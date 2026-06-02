"""Tests de sesion_manager: get_or_create_sesion serializa con advisory lock."""
from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.models.sesion import Sesion
from app.services.sesion_manager import get_or_create_sesion


def _mock_db_sin_sesion_existente() -> AsyncMock:
    """AsyncSession mock cuyo SELECT devuelve None (no hay sesión)."""
    session = AsyncMock()
    session.execute = AsyncMock()
    session.flush = AsyncMock()
    session.add = MagicMock()
    session.delete = AsyncMock()
    select_result = MagicMock()
    select_result.scalar_one_or_none.return_value = None
    session.execute.return_value = select_result
    return session


def _mock_db_con_sesion(sesion: Sesion) -> AsyncMock:
    session = AsyncMock()
    session.execute = AsyncMock()
    session.flush = AsyncMock()
    session.add = MagicMock()
    session.delete = AsyncMock()
    select_result = MagicMock()
    select_result.scalar_one_or_none.return_value = sesion
    session.execute.return_value = select_result
    return session


@pytest.mark.asyncio
async def test_get_or_create_crea_nueva_si_no_existe() -> None:
    db = _mock_db_sin_sesion_existente()
    sesion, nueva = await get_or_create_sesion(db, "+18091234567")
    assert nueva is True
    assert sesion.telefono_whatsapp == "+18091234567"
    # advisory lock + SELECT (uno por get_sesion_activa)
    assert db.execute.await_count >= 2
    # primer execute es el advisory lock
    first_call_sql = str(db.execute.await_args_list[0].args[0])
    assert "pg_advisory_xact_lock" in first_call_sql
    db.add.assert_called_once()


@pytest.mark.asyncio
async def test_get_or_create_devuelve_existente_sin_crear() -> None:
    ahora = datetime.now(timezone.utc)
    existente = Sesion()
    existente.telefono_whatsapp = "+18091234567"
    existente.creada_en = ahora
    existente.expira_en = ahora + timedelta(minutes=20)
    existente.ultimo_mensaje = ahora
    existente.autenticado = False
    existente.paso = "saludo"
    existente.paso_temporal = {}

    db = _mock_db_con_sesion(existente)
    sesion, nueva = await get_or_create_sesion(db, "+18091234567")
    assert nueva is False
    assert sesion is existente
    db.add.assert_not_called()


@pytest.mark.asyncio
async def test_get_or_create_adquiere_advisory_lock_antes_del_select() -> None:
    db = _mock_db_sin_sesion_existente()
    await get_or_create_sesion(db, "+18091234567")
    # primera llamada execute debe ser el advisory lock con el teléfono como param
    first_call = db.execute.await_args_list[0]
    sql = str(first_call.args[0])
    params = first_call.args[1] if len(first_call.args) > 1 else first_call.kwargs.get("parameters")
    assert "pg_advisory_xact_lock" in sql
    assert params == {"tel": "+18091234567"}
