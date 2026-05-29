'use client';

import { useEffect, useRef } from 'react';

type EventHandler = (data: Record<string, unknown> | null) => void;

interface UseEventStreamOptions {
  /** URL del endpoint SSE. `null` desactiva la suscripción (sin re-conectar). */
  url: string | null;
  /** Map de event-name → handler. Solo se setea una vez al inicio (lee siempre la versión actual via ref). */
  events: Record<string, EventHandler>;
  onError?: (event: Event) => void;
  onOpen?: () => void;
}

/**
 * Hook para suscribirse a un stream SSE con cookies httpOnly.
 *
 * - `withCredentials: true` envía la cookie de auth automáticamente.
 * - Auto-reconnect lo maneja el browser EventSource (built-in).
 * - Re-renders no re-crean el EventSource: solo cambios en `url` lo hacen.
 */
export function useEventStream({
  url,
  events,
  onError,
  onOpen,
}: UseEventStreamOptions) {
  // Refs para que los handlers siempre vean los closures actualizados sin
  // disparar reconexiones cuando el componente padre re-renderiza.
  const eventsRef = useRef(events);
  eventsRef.current = events;
  const onErrorRef = useRef(onError);
  onErrorRef.current = onError;
  const onOpenRef = useRef(onOpen);
  onOpenRef.current = onOpen;

  useEffect(() => {
    if (!url) return;

    const es = new EventSource(url, { withCredentials: true });

    const handlers: Array<[string, (e: MessageEvent) => void]> = [];
    for (const name of Object.keys(eventsRef.current)) {
      const handler = (e: MessageEvent) => {
        try {
          const data = e.data ? JSON.parse(e.data) : null;
          eventsRef.current[name]?.(data);
        } catch (err) {
          console.error(`[SSE] error al parsear evento "${name}":`, err);
        }
      };
      es.addEventListener(name, handler);
      handlers.push([name, handler]);
    }

    es.onopen = () => {
      onOpenRef.current?.();
    };
    es.onerror = (event) => {
      onErrorRef.current?.(event);
    };

    return () => {
      for (const [name, h] of handlers) {
        es.removeEventListener(name, h);
      }
      es.close();
    };
  }, [url]);
}
