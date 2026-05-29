'use client';

import { useQuery } from '@tanstack/react-query';

import { apiClient } from './client';
import type { DashboardResponse } from './types';

export const DASHBOARD_QUERY_KEY = ['dashboard'] as const;

async function getDashboard(): Promise<DashboardResponse> {
  const { data } = await apiClient.get<DashboardResponse>('/dashboard');
  return data;
}

/**
 * Hook para consumir el endpoint del dashboard.
 * Auto-refresca cada 60s para mantener KPIs frescos.
 */
export function useDashboard() {
  return useQuery({
    queryKey: DASHBOARD_QUERY_KEY,
    queryFn: getDashboard,
    refetchInterval: 60_000,
    staleTime: 30_000,
  });
}
