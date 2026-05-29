"""In-memory event bus para Server-Sent Events.

CAVEAT MULTI-REPLICA: este bus funciona dentro de UN proceso. En K8s con
varias replicas, eventos publicados en un pod no llegan a suscriptores
de otros pods. Para producción multi-replica, sustituir por Redis pub/sub
(redis.asyncio) o NATS, manteniendo la misma API pública.
"""
import asyncio
import json
from collections.abc import AsyncIterator, Awaitable, Callable
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from app.core.logging import logger

_QUEUE_MAX = 100
_HEARTBEAT_SECONDS = 15


@dataclass(frozen=True)
class Event:
    """Evento publicado en el bus."""

    type: str
    data: dict[str, Any]
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


class EventBus:
    """Pub/sub en memoria, thread-safe por evento loop."""

    def __init__(self) -> None:
        self._channels: dict[str, set[asyncio.Queue[Event]]] = {}
        self._lock = asyncio.Lock()

    async def subscribe(
        self, channel: str, maxsize: int = _QUEUE_MAX
    ) -> tuple[asyncio.Queue[Event], Callable[[], Awaitable[None]]]:
        """Suscribe al canal. Retorna (queue, cleanup_fn).

        Llamá a cleanup_fn() cuando termine la conexión SSE para liberar la queue.
        """
        q: asyncio.Queue[Event] = asyncio.Queue(maxsize=maxsize)
        async with self._lock:
            self._channels.setdefault(channel, set()).add(q)

        async def unsubscribe() -> None:
            async with self._lock:
                subs = self._channels.get(channel)
                if subs is not None:
                    subs.discard(q)
                    if not subs:
                        del self._channels[channel]

        return q, unsubscribe

    async def publish(self, channel: str, event: Event) -> None:
        """Publica un evento en el canal. No bloquea si un subscriber es lento."""
        async with self._lock:
            queues = list(self._channels.get(channel, set()))
        for q in queues:
            try:
                q.put_nowait(event)
            except asyncio.QueueFull:
                logger.warning(
                    f"EventBus queue llena, evento descartado | channel={channel}"
                )


# Singleton para usar desde toda la app
bus = EventBus()


# ── Canales ──────────────────────────────────────────────────────────────────

CHANNEL_SESIONES = "sesiones"


def channel_conversacion(cedula: str) -> str:
    """Genera el nombre de canal para una conversación específica."""
    return f"conversacion:{cedula}"


# ── Helpers SSE ──────────────────────────────────────────────────────────────


def _format_sse(event: Event) -> str:
    """Formatea un Event como mensaje del protocolo SSE."""
    payload = {**event.data, "timestamp": event.timestamp.isoformat()}
    return f"event: {event.type}\ndata: {json.dumps(payload, default=str)}\n\n"


async def stream_channel(channel: str) -> AsyncIterator[str]:
    """Generador async para FastAPI StreamingResponse.

    Envía un heartbeat cada 15s para mantener viva la conexión a través
    de proxies (Next.js rewrite, nginx) que cierran conexiones idle.
    """
    q, unsubscribe = await bus.subscribe(channel)
    try:
        yield ": connected\n\n"
        while True:
            try:
                event = await asyncio.wait_for(q.get(), timeout=_HEARTBEAT_SECONDS)
                yield _format_sse(event)
            except TimeoutError:
                yield ": ping\n\n"
    finally:
        await unsubscribe()


SSE_HEADERS = {
    "Cache-Control": "no-cache, no-transform",
    "X-Accel-Buffering": "no",  # nginx: no bufferear
    "Connection": "keep-alive",
}
