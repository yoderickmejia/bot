'use client';

import { useQuery, useQueryClient } from '@tanstack/react-query';

import { useEventStream } from '@/lib/hooks/useEventStream';
import { apiClient } from './client';
import type { ConversacionResponse, HistorialEnriched } from './types';

export const conversacionesKeys = {
  all: ['conversaciones'] as const,
  detail: (cedula: string) =>
    [...conversacionesKeys.all, 'detail', cedula] as const,
};

async function getHistorial(
  cedula: string,
  limite = 200,
): Promise<HistorialEnriched> {
  const { data } = await apiClient.get<HistorialEnriched>(
    `/conversaciones/${encodeURIComponent(cedula)}`,
    { params: { limite } },
  );
  return data;
}

export function useHistorial(cedula: string | undefined) {
  return useQuery({
    queryKey: cedula ? conversacionesKeys.detail(cedula) : ['conversaciones', 'disabled'],
    queryFn: () => getHistorial(cedula!),
    enabled: Boolean(cedula),
  });
}

/**
 * Conecta al SSE de la conversación y appendea mensajes nuevos al cache.
 * Se desactiva cuando `cedula` es undefined (no hay conversación abierta).
 */
export function useConversacionLiveUpdates(cedula: string | undefined) {
  const queryClient = useQueryClient();

  useEventStream({
    url: cedula ? `/api/v1/admin/conversaciones/${encodeURIComponent(cedula)}/stream` : null,
    events: {
      'message.created': (data) => {
        if (!cedula || !data) return;
        queryClient.setQueryData<HistorialEnriched>(
          conversacionesKeys.detail(cedula),
          (old) => {
            if (!old) return old;
            // Evitar duplicados si el mensaje ya está en el historial
            if (old.mensajes.some((m) => m.id === data.id)) return old;
            const nuevo: ConversacionResponse = {
              id: data.id as string,
              cedula: data.cedula as string,
              telefono_whatsapp: data.telefono_whatsapp as string,
              rol: data.rol as 'user' | 'bot',
              contenido: data.contenido as string,
              metadata_extra: (data.metadata_extra as Record<string, unknown> | null) ?? null,
              timestamp: data.timestamp as string,
            };
            return {
              ...old,
              total_mensajes: old.total_mensajes + 1,
              mensajes: [...old.mensajes, nuevo],
            };
          },
        );
      },
    },
  });
}
