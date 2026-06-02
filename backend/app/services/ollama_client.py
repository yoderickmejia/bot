import json
from typing import Any

import httpx
from pydantic import ValidationError
from tenacity import (
    retry,
    retry_if_exception,
    stop_after_attempt,
    wait_exponential,
)

from app.config import settings
from app.core.logging import logger
from app.schemas.ollama import ACCION_FALLBACK, AccionOllama


# Mensaje de contenido cuando el JSON de Ollama es inválido
_MSG_FALLBACK = "No pude entender tu mensaje. ¿Podés repetirlo de otra forma?"


def _parse_accion(raw_content: str) -> AccionOllama:
    """Parsea y valida el contenido de texto de Ollama como AccionOllama.

    Si el contenido tiene texto antes/después del JSON (caso común con Mistral),
    intenta extraer el primer objeto JSON válido.

    Returns:
        AccionOllama validada, o ACCION_FALLBACK si el parsing falla.
    """
    # Intento 1: parsear directamente
    try:
        data = json.loads(raw_content.strip())
        return _validate_accion(data)
    except (json.JSONDecodeError, ValueError):
        pass

    # Intento 2: buscar el primer '{...}' en el texto (Ollama a veces agrega texto extra)
    start = raw_content.find("{")
    end = raw_content.rfind("}") + 1
    if start != -1 and end > start:
        try:
            data = json.loads(raw_content[start:end])
            return _validate_accion(data)
        except (json.JSONDecodeError, ValueError):
            pass

    logger.warning(
        "No se pudo extraer JSON válido de la respuesta de Ollama | "
        f"raw_content_preview={raw_content[:200]!r}"
    )
    return ACCION_FALLBACK


# Acciones que no requieren datos: si el modelo manda "datos": "", null, o ausente,
# lo normalizamos a {} para que Pydantic valide sin error.
_ACCIONES_SIN_DATOS = {
    "calcular_vacaciones",
    "calcular_fecha_pago",
    "consultar_solicitudes",
    "ayuda",
}


def _normalize_datos(data: dict[str, Any]) -> dict[str, Any]:
    """Saneo defensivo: modelos chicos a veces emiten "datos": "" o "datos": null.

    Para acciones que no requieren datos, lo reescribimos a {}.
    """
    accion = data.get("accion")
    datos = data.get("datos")
    if accion in _ACCIONES_SIN_DATOS and not isinstance(datos, dict):
        data["datos"] = {}
    return data


def _validate_accion(data: dict[str, Any]) -> AccionOllama:
    """Valida el dict contra el schema AccionOllama (discriminated union).

    Raises:
        ValueError: si la validación Pydantic falla.
    """
    from pydantic import TypeAdapter

    data = _normalize_datos(data)
    adapter: "TypeAdapter[AccionOllama]" = TypeAdapter(AccionOllama)  # type: ignore[type-arg]
    try:
        return adapter.validate_python(data)
    except ValidationError as exc:
        logger.warning(f"JSON de Ollama no cumple schema | error={exc}")
        raise ValueError("schema inválido") from exc


def _is_retryable_5xx(exc: BaseException) -> bool:
    """Reintenta también 5xx transitorios de Ollama (p.ej. presión momentánea de RAM)."""
    if isinstance(exc, httpx.RequestError):
        return True
    if isinstance(exc, httpx.HTTPStatusError):
        return exc.response.status_code >= 500
    return False


@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=1, max=10),
    retry=retry_if_exception(_is_retryable_5xx),
    reraise=False,
)
async def _call_ollama_api(
    messages: list[dict[str, str]],
    client: httpx.AsyncClient,
) -> str:
    """Hace el POST a /api/chat de Ollama con retry automático.

    Args:
        messages: Array de mensajes en formato Ollama (role + content).
        client: Cliente httpx ya configurado con timeout.

    Returns:
        Contenido de texto de la respuesta del asistente.

    Raises:
        httpx.RequestError: Si fallan los 3 intentos (reraise=False lo convierte en None).
    """
    url = f"{settings.ollama_url}/api/chat"
    payload = {
        "model": settings.ollama_model,
        "messages": messages,
        "stream": False,
        "format": "json",
        "options": {
            "temperature": 0.3,
            "num_predict": 128,
        },
    }

    logger.debug(f"Llamando a Ollama | url={url} | messages_count={len(messages)}")
    response = await client.post(url, json=payload)
    response.raise_for_status()

    data = response.json()
    content: str = data["message"]["content"]
    logger.debug(f"Respuesta cruda de Ollama | content_preview={content[:300]!r}")
    return content


async def get_accion(
    system_prompt: str,
    historial: list[dict[str, str]],
    mensaje_usuario: str,
    telefono_whatsapp: str | None = None,
) -> AccionOllama:
    """Envía el contexto a Ollama y retorna la acción validada.

    El historial son los últimos 5 mensajes de la conversación.
    Si Ollama falla o devuelve JSON inválido, retorna ACCION_FALLBACK.

    Args:
        system_prompt: System prompt completo de RHRobot (identidad + datos empleado + reglas).
        historial: Lista de mensajes previos como [{"role": "user"|"assistant", "content": "..."}].
        mensaje_usuario: Mensaje nuevo del empleado.
        telefono_whatsapp: Para logging contextual.

    Returns:
        AccionOllama validada con Pydantic.
    """
    messages: list[dict[str, str]] = [
        {"role": "system", "content": system_prompt},
        *historial,
        {"role": "user", "content": mensaje_usuario},
    ]

    logger.debug(
        f"Enviando a Ollama | telefono={telefono_whatsapp} | "
        f"historial_len={len(historial)} | "
        f"system_prompt_preview={system_prompt[:150]!r}"
    )

    raw_content: str | None = None
    try:
        async with httpx.AsyncClient(
            timeout=httpx.Timeout(settings.ollama_timeout)
        ) as client:
            raw_content = await _call_ollama_api(messages, client)
    except Exception as exc:
        logger.error(
            f"Error al llamar Ollama (todos los reintentos fallaron) | "
            f"telefono={telefono_whatsapp} | error={exc}"
        )
        return ACCION_FALLBACK

    if raw_content is None:
        logger.error(f"Ollama devolvió None | telefono={telefono_whatsapp}")
        return ACCION_FALLBACK

    return _parse_accion(raw_content)
