'use client';

import axios, { AxiosError, type AxiosInstance } from 'axios';

/**
 * Callback que el AuthProvider registra para reaccionar a respuestas 401.
 * Cuando cualquier endpoint retorna 401, se invoca este handler para:
 *   - limpiar el user del AuthContext
 *   - redirigir a /login
 *
 * Se mantiene como variable de módulo (no se importa AuthContext directamente
 * acá para evitar dependencia circular: el cliente axios se usa DENTRO del
 * AuthProvider).
 */
let onUnauthorized: (() => void) | null = null;

export function setUnauthorizedHandler(handler: (() => void) | null): void {
  onUnauthorized = handler;
}

/**
 * Cliente axios preconfigurado para la API del portal admin.
 *
 * - baseURL: '/api/v1/admin' (relativo) — mismo origen en producción (vía
 *   nginx Ingress) y proxy en desarrollo (vía next.config.mjs rewrite).
 * - withCredentials: true — el navegador envía automáticamente la cookie
 *   httpOnly `dwn_auth` en cada request. El frontend nunca ve el token.
 * - Interceptor 401: dispara onUnauthorized para invalidar la sesión local.
 */
export const apiClient: AxiosInstance = axios.create({
  baseURL: '/api/v1/admin',
  withCredentials: true,
  headers: {
    'Content-Type': 'application/json',
  },
  timeout: 30_000,
});

apiClient.interceptors.response.use(
  (response) => response,
  (error: AxiosError) => {
    if (error.response?.status === 401 && onUnauthorized) {
      onUnauthorized();
    }
    return Promise.reject(error);
  },
);

/**
 * Extrae un mensaje de error legible desde una respuesta axios.
 * Útil para mostrar toasts o mensajes inline.
 */
export function extractApiErrorMessage(error: unknown): string {
  if (error instanceof AxiosError) {
    const detail = error.response?.data?.detail;
    if (typeof detail === 'string') return detail;
    if (Array.isArray(detail) && detail[0]?.msg) return detail[0].msg;
    if (error.message) return error.message;
  }
  return 'Ocurrió un error inesperado';
}
