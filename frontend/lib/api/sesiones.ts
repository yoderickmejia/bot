'use client';

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';

import { useEventStream } from '@/lib/hooks/useEventStream';
import { apiClient } from './client';
import type { SesionListEnriched } from './types';

export const sesionesKeys = {
  all: ['sesiones'] as const,
  list: (filters: ListFilters) => [...sesionesKeys.all, 'list', filters] as const,
};

export interface ListFilters {
  solo_autenticadas: boolean;
  por_expirar: boolean;
  q: string;
}

async function listSesiones(filters: ListFilters): Promise<SesionListEnriched> {
  const params: Record<string, string> = {};
  if (filters.solo_autenticadas) params.solo_autenticadas = 'true';
  if (filters.por_expirar) params.por_expirar = 'true';
  if (filters.q) params.q = filters.q;
  const { data } = await apiClient.get<SesionListEnriched>('/sesiones', { params });
  return data;
}

/**
 * Query de sesiones con auto-refresh cada 15s (los timers para "expira en"
 * se calculan client-side desde `expira_en`).
 */
export function useSesiones(filters: ListFilters) {
  return useQuery({
    queryKey: sesionesKeys.list(filters),
    queryFn: () => listSesiones(filters),
    placeholderData: (prev) => prev,
    refetchInterval: 15_000,
  });
}

/**
 * Conecta al stream SSE `/sesiones/stream` e invalida queries cuando
 * llega cualquier `session.changed`.
 */
export function useSesionesLiveUpdates() {
  const queryClient = useQueryClient();
  useEventStream({
    url: '/api/v1/admin/sesiones/stream',
    events: {
      'session.changed': () => {
        void queryClient.invalidateQueries({ queryKey: sesionesKeys.all });
      },
    },
  });
}

export function useRevokeSesionMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (telefono: string) => {
      await apiClient.delete(`/sesiones/${encodeURIComponent(telefono)}`);
    },
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: sesionesKeys.all });
    },
  });
}
