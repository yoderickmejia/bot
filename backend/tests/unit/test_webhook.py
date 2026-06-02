"""Tests del webhook de WhatsApp vía Twilio: validación de X-Twilio-Signature.

El webhook es POST-only y valida la firma X-Twilio-Signature (HMAC-SHA1 sobre
URL + params, con el Auth Token) usando el RequestValidator oficial de Twilio.
Sin firma válida → 403. Con firma válida siempre responde 200 (TwiML vacío),
incluso ante payloads no procesables (callbacks de estado), porque un error HTTP
haría que Twilio reintentara el mensaje.
"""
from unittest.mock import AsyncMock, patch

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from twilio.request_validator import RequestValidator

from app.config import settings
from app.db.postgres import get_db_session
from app.routers.webhook import router as webhook_router

# URL que el TestClient usa y que el server reconstruye al validar la firma
# (twilio_webhook_base_url está vacío en tests → se usa str(request.url)).
_WEBHOOK_URL = "http://testserver/api/v1/webhook"


@pytest.fixture
def client(mock_db: AsyncMock) -> TestClient:
    app = FastAPI()
    app.include_router(webhook_router, prefix="/api/v1")

    async def _override_db():
        yield mock_db

    # get_db_session se resuelve ANTES del cuerpo del endpoint (incluso en 403),
    # así que hay que sobreescribirlo para no abrir una conexión real a Postgres.
    app.dependency_overrides[get_db_session] = _override_db
    return TestClient(app)


def _firma(params: dict[str, str]) -> str:
    """Firma X-Twilio-Signature válida para `params` (mismo algoritmo que valida el server)."""
    return RequestValidator(settings.twilio_auth_token).compute_signature(_WEBHOOK_URL, params)


def _params_texto() -> dict[str, str]:
    """Params típicos de un mensaje de texto entrante de WhatsApp vía Twilio."""
    return {
        "MessageSid": "SM" + "0" * 32,
        "AccountSid": "AC" + "0" * 32,
        "From": "whatsapp:+18091234567",
        "To": "whatsapp:+14155238886",
        "Body": "hola",
        "NumMedia": "0",
    }


def test_post_webhook_sin_firma_devuelve_403(client: TestClient) -> None:
    response = client.post("/api/v1/webhook", data=_params_texto())
    assert response.status_code == 403


def test_post_webhook_firma_invalida_devuelve_403(client: TestClient) -> None:
    response = client.post(
        "/api/v1/webhook",
        data=_params_texto(),
        headers={"X-Twilio-Signature": "ZmlybWEgaW52YWxpZGE="},  # base64 cualquiera
    )
    assert response.status_code == 403


def test_post_webhook_firma_vacia_devuelve_403(client: TestClient) -> None:
    response = client.post(
        "/api/v1/webhook",
        data=_params_texto(),
        headers={"X-Twilio-Signature": ""},
    )
    assert response.status_code == 403


def test_post_webhook_firma_valida_mensaje_texto_devuelve_200(client: TestClient) -> None:
    """Firma válida + texto: pasa la firma, procesa (mockeado) y responde 200 con TwiML."""
    params = _params_texto()
    with patch("app.routers.webhook._procesar_mensaje", new=AsyncMock()) as mock_proc:
        response = client.post(
            "/api/v1/webhook",
            data=params,
            headers={"X-Twilio-Signature": _firma(params)},
        )
    assert response.status_code == 200
    assert "<Response>" in response.text  # TwiML vacío
    mock_proc.assert_awaited_once()


def test_post_webhook_firma_valida_sin_from_devuelve_200_sin_procesar(client: TestClient) -> None:
    """Firma válida pero sin 'From' (callback de estado): no procesa, responde 200."""
    params = {"MessageStatus": "delivered", "MessageSid": "SM" + "0" * 32}
    with patch("app.routers.webhook._procesar_mensaje", new=AsyncMock()) as mock_proc:
        response = client.post(
            "/api/v1/webhook",
            data=params,
            headers={"X-Twilio-Signature": _firma(params)},
        )
    assert response.status_code == 200
    mock_proc.assert_not_awaited()


def test_post_webhook_firma_valida_media_responde_no_soportado(client: TestClient) -> None:
    """Firma válida + media (NumMedia>0): responde 200 y avisa que no se soporta media."""
    params = _params_texto() | {"NumMedia": "1"}
    with patch(
        "app.routers.webhook.send_unsupported_message_response", new=AsyncMock()
    ) as mock_unsup, patch("app.routers.webhook._procesar_mensaje", new=AsyncMock()) as mock_proc:
        response = client.post(
            "/api/v1/webhook",
            data=params,
            headers={"X-Twilio-Signature": _firma(params)},
        )
    assert response.status_code == 200
    mock_unsup.assert_awaited_once()
    mock_proc.assert_not_awaited()


def test_post_webhook_firma_valida_body_vacio_devuelve_200_sin_procesar(client: TestClient) -> None:
    """Firma válida + Body vacío (callback de estado): no procesa, responde 200."""
    params = _params_texto() | {"Body": ""}
    with patch("app.routers.webhook._procesar_mensaje", new=AsyncMock()) as mock_proc:
        response = client.post(
            "/api/v1/webhook",
            data=params,
            headers={"X-Twilio-Signature": _firma(params)},
        )
    assert response.status_code == 200
    mock_proc.assert_not_awaited()
