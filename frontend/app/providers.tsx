'use client';

import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { ReactQueryDevtools } from '@tanstack/react-query-devtools';
import { useState, type ReactNode } from 'react';
import type { AxiosError } from 'axios';
import { Toaster } from 'sonner';

import { AuthProvider } from '@/lib/auth/AuthContext';

/**
 * Configuración global de TanStack Query.
 * - No reintenta 401/403/404 (errores de auth/permiso/recurso no deben reintentar)
 * - staleTime 30s para evitar refetch agresivo en navegación normal
 * - refetchOnWindowFocus desactivado: el portal admin no requiere refresco automático
 */
function makeQueryClient(): QueryClient {
  return new QueryClient({
    defaultOptions: {
      queries: {
        staleTime: 30_000,
        retry: (failureCount, error) => {
          const status = (error as AxiosError | undefined)?.response?.status;
          if (status === 401 || status === 403 || status === 404) {
            return false;
          }
          return failureCount < 2;
        },
        refetchOnWindowFocus: false,
      },
      mutations: {
        retry: false,
      },
    },
  });
}

export function Providers({ children }: { children: ReactNode }) {
  // useState para que el QueryClient sobreviva a re-renders pero se cree una sola vez
  // por instancia de Providers (evita compartir state entre usuarios en SSR).
  const [queryClient] = useState(makeQueryClient);

  return (
    <QueryClientProvider client={queryClient}>
      <AuthProvider>{children}</AuthProvider>
      <Toaster
        position="top-right"
        richColors
        closeButton
        toastOptions={{
          style: { fontFamily: 'var(--font-inter)' },
        }}
      />
      {process.env.NODE_ENV === 'development' && (
        <ReactQueryDevtools initialIsOpen={false} buttonPosition="bottom-right" />
      )}
    </QueryClientProvider>
  );
}
