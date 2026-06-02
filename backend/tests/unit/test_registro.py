"""Tests del endpoint de registro POST /api/v1/admin/register.

Sigue el mismo patrón que test_webhook.py: TestClient + override de
get_db_session con el mock_db de conftest (no se toca una BD real).

Cubre: registro exitoso + auto-login (cookie), restricción de dominio,
política de contraseña, nombre inválido, email duplicado (409), protección
CSRF (header Origin) y rate limiting (429).
"""
import uuid
from collections.abc import Iterator
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi.testclient import TestClient

from app.config import settings
from app.core.rate_limit import limiter
from app.db.postgres import get_db_session
from app.main import app

REGISTER_URL = "/api/v1/admin/register"

# El middleware CSRF exige header Origin permitido en mutations del portal.
ORIGIN = settings.frontend_origins_list[0]
HEADERS = {"Origin": ORIGIN}

VALID_PAYLOAD = {
    "nombre": "Juana Pérez",
    "email": "juana.perez@dwn.com.do",
    "password": "Segura1234",
}


@pytest.fixture(autouse=True)
def _rate_limit_off() -> Iterator[None]:
    """Desactiva y limpia el rate limiter por defecto en cada test.

    Así los tests funcionales no se ven afectados por el contador global en
    memoria del limiter. El test de rate limit lo reactiva explícitamente.
    """
    limiter.reset()
    limiter.enabled = False
    yield
    limiter.reset()
    limiter.enabled = False


@pytest.fixture
def client(mock_db: AsyncMock) -> Iterator[TestClient]:
    """TestClient con get_db_session apuntando al mock_db.

    Además, `db.add(admin)` asigna un id (en la BD real lo haría el default
    uuid4 al hacer flush; con el mock hay que simularlo para que UserResponse
    pueda serializar el id).
    """
    mock_db.add = MagicMock(
        side_effect=lambda obj: setattr(obj, "id", uuid.uuid4())
    )

    def _override_db() -> Iterator[AsyncMock]:
        yield mock_db

    app.dependency_overrides[get_db_session] = _override_db
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_registro_exitoso_setea_cookie(client: TestClient) -> None:
    resp = client.post(REGISTER_URL, json=VALID_PAYLOAD, headers=HEADERS)

    assert resp.status_code == 201, resp.text
    body = resp.json()
    assert body["ok"] is True
    assert body["user"]["email"] == "juana.perez@dwn.com.do"
    assert body["user"]["nombre"] == "Juana Pérez"
    assert body["user"]["rol"] == "admin"
    # Auto-login: cookie httpOnly seteada con el JWT.
    assert settings.cookie_name in resp.cookies


def test_registro_normaliza_email_a_minusculas(client: TestClient) -> None:
    payload = {**VALID_PAYLOAD, "email": "Juana.PEREZ@DWN.com.do"}
    resp = client.post(REGISTER_URL, json=payload, headers=HEADERS)

    assert resp.status_code == 201, resp.text
    assert resp.json()["user"]["email"] == "juana.perez@dwn.com.do"


def test_registro_dominio_no_permitido(client: TestClient) -> None:
    payload = {**VALID_PAYLOAD, "email": "alguien@gmail.com"}
    resp = client.post(REGISTER_URL, json=payload, headers=HEADERS)

    assert resp.status_code == 422, resp.text
    assert "dominios" in resp.text.lower()


@pytest.mark.parametrize(
    "password",
    [
        "Corta1",          # < 10 caracteres
        "solominuscula1",  # sin mayúscula
        "SOLOMAYUS123",    # sin minúscula
        "SinNumeros",      # sin dígito
    ],
)
def test_registro_password_debil(client: TestClient, password: str) -> None:
    payload = {**VALID_PAYLOAD, "password": password}
    resp = client.post(REGISTER_URL, json=payload, headers=HEADERS)

    assert resp.status_code == 422, resp.text


def test_registro_nombre_corto(client: TestClient) -> None:
    payload = {**VALID_PAYLOAD, "nombre": "Jo"}
    resp = client.post(REGISTER_URL, json=payload, headers=HEADERS)

    assert resp.status_code == 422, resp.text


def test_registro_email_duplicado(client: TestClient, mock_db: AsyncMock) -> None:
    # Simula que ya existe un admin con ese email: el SELECT inicial devuelve un id.
    existente = MagicMock()
    existente.scalar_one_or_none.return_value = uuid.uuid4()
    mock_db.execute = AsyncMock(return_value=existente)

    resp = client.post(REGISTER_URL, json=VALID_PAYLOAD, headers=HEADERS)

    assert resp.status_code == 409, resp.text
    assert "ya existe" in resp.text.lower()


def test_registro_sin_origin_es_rechazado_csrf(client: TestClient) -> None:
    # Sin header Origin, el middleware CSRF bloquea la mutation con 403.
    resp = client.post(REGISTER_URL, json=VALID_PAYLOAD)

    assert resp.status_code == 403, resp.text


def test_registro_rate_limit(client: TestClient) -> None:
    limiter.reset()
    limiter.enabled = True

    headers = {**HEADERS, "X-Forwarded-For": "203.0.113.7"}

    # Los primeros 5 pasan (mismo mock => siempre "no existe").
    for i in range(5):
        payload = {**VALID_PAYLOAD, "email": f"user{i}@dwn.com.do"}
        ok = client.post(REGISTER_URL, json=payload, headers=headers)
        assert ok.status_code == 201, f"intento {i}: {ok.text}"

    # El 6º desde la misma IP excede el límite (5/15min) → 429.
    payload = {**VALID_PAYLOAD, "email": "user6@dwn.com.do"}
    bloqueado = client.post(REGISTER_URL, json=payload, headers=headers)
    assert bloqueado.status_code == 429, bloqueado.text
