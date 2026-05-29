'use client';

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';

import { apiClient } from './client';
import type {
  EstadoSolicitud,
  SolicitudDetail,
  SolicitudListEnriched,
  SolicitudResponse,
  SolicitudesFilters,
} from './types';

// ── Query keys ───────────────────────────────────────────────────────────────

export const solicitudesKeys = {
  all: ['solicitudes'] as const,
  list: (filters: SolicitudesFilters) =>
    [...solicitudesKeys.all, 'list', filters] as const,
  detail: (id: string) => [...solicitudesKeys.all, 'detail', id] as const,
};

// ── Helpers ──────────────────────────────────────────────────────────────────

function buildListParams(filters: SolicitudesFilters): Record<string, string> {
  const params: Record<string, string> = {
    limit: String(filters.limit),
    offset: String(filters.offset),
  };
  if (filters.estado) params.estado = filters.estado;
  if (filters.cedula) params.cedula = filters.cedula;
  if (filters.tipo) params.tipo = filters.tipo;
  if (filters.q) params.q = filters.q;
  return params;
}

// ── Queries ──────────────────────────────────────────────────────────────────

async function listSolicitudes(
  filters: SolicitudesFilters,
): Promise<SolicitudListEnriched> {
  const { data } = await apiClient.get<SolicitudListEnriched>('/solicitudes', {
    params: buildListParams(filters),
  });
  return data;
}

async function getSolicitud(id: string): Promise<SolicitudDetail> {
  const { data } = await apiClient.get<SolicitudDetail>(`/solicitudes/${id}`);
  return data;
}

export function useSolicitudes(filters: SolicitudesFilters) {
  return useQuery({
    queryKey: solicitudesKeys.list(filters),
    queryFn: () => listSolicitudes(filters),
    placeholderData: (prev) => prev, // mantener datos previos durante refetch
    refetchInterval: 30_000,
  });
}

export function useSolicitud(id: string | undefined) {
  return useQuery({
    queryKey: id ? solicitudesKeys.detail(id) : ['solicitudes', 'detail', 'disabled'],
    queryFn: () => getSolicitud(id!),
    enabled: Boolean(id),
  });
}

// ── Mutations ────────────────────────────────────────────────────────────────

function invalidateAll(queryClient: ReturnType<typeof useQueryClient>, id?: string) {
  void queryClient.invalidateQueries({ queryKey: solicitudesKeys.all });
  if (id) {
    void queryClient.invalidateQueries({ queryKey: solicitudesKeys.detail(id) });
  }
  // El dashboard también muestra contadores de solicitudes
  void queryClient.invalidateQueries({ queryKey: ['dashboard'] });
}

export function useUpdateEstadoMutation(id: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (estado: EstadoSolicitud) => {
      const { data } = await apiClient.put<SolicitudResponse>(
        `/solicitudes/${id}/estado`,
        { estado },
      );
      return data;
    },
    onMutate: async (newEstado) => {
      await queryClient.cancelQueries({ queryKey: solicitudesKeys.detail(id) });
      const previous = queryClient.getQueryData<SolicitudDetail>(
        solicitudesKeys.detail(id),
      );
      if (previous) {
        queryClient.setQueryData<SolicitudDetail>(solicitudesKeys.detail(id), {
          ...previous,
          estado: newEstado,
        });
      }
      return { previous };
    },
    onError: (_err, _vars, ctx) => {
      if (ctx?.previous) {
        queryClient.setQueryData(solicitudesKeys.detail(id), ctx.previous);
      }
    },
    onSettled: () => invalidateAll(queryClient, id),
  });
}

export function useUploadPdfMutation(id: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (file: File) => {
      const formData = new FormData();
      formData.append('archivo', file);
      const { data } = await apiClient.post<SolicitudResponse>(
        `/solicitudes/${id}/pdf`,
        formData,
        {
          headers: { 'Content-Type': 'multipart/form-data' },
        },
      );
      return data;
    },
    onSuccess: () => invalidateAll(queryClient, id),
  });
}

export function useDeletePdfMutation(id: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async () => {
      await apiClient.delete(`/solicitudes/${id}/pdf`);
    },
    onSuccess: () => invalidateAll(queryClient, id),
  });
}

export function useSendPdfMutation(id: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async () => {
      const { data } = await apiClient.post<{ mensaje: string }>(
        `/solicitudes/${id}/enviar-pdf`,
      );
      return data;
    },
    onSuccess: () => invalidateAll(queryClient, id),
  });
}
