'use client';

import { useQuery } from '@tanstack/react-query';

import { apiClient } from './client';
import type { EmpleadoBusqueda } from './types';

export const empleadosKeys = {
  all: ['empleados'] as const,
  buscar: (q: string) => [...empleadosKeys.all, 'buscar', q] as const,
};

/**
 * Busca un empleado en Eikon por cédula O número de empleado.
 * Lanza si no se encuentra (404) o si SQL Server no responde (503).
 */
export async function buscarEmpleado(q: string): Promise<EmpleadoBusqueda> {
  const { data } = await apiClient.get<EmpleadoBusqueda>('/empleados/buscar', {
    params: { q },
  });
  return data;
}

/** Hook react-query equivalente, por si se necesita búsqueda reactiva con caché. */
export function useBuscarEmpleado(q: string | undefined) {
  return useQuery({
    queryKey: q ? empleadosKeys.buscar(q) : ['empleados', 'disabled'],
    queryFn: () => buscarEmpleado(q!),
    enabled: Boolean(q),
    retry: false, // 404 = no encontrado, no tiene sentido reintentar
  });
}
