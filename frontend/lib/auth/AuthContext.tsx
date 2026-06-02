'use client';

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useRef,
  type ReactNode,
} from 'react';
import { usePathname, useRouter } from 'next/navigation';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';

import { apiClient, setUnauthorizedHandler } from '@/lib/api/client';

/**
 * Datos del usuario autenticado retornados por GET /api/v1/admin/me.
 * Coincide 1:1 con UserResponse del backend.
 */
export interface User {
  id: string;
  email: string;
  nombre: string;
  rol: 'admin' | 'viewer';
}

interface LoginResponse {
  ok: boolean;
  user: User;
}

export interface AuthContextValue {
  user: User | null;
  /** true durante el bootstrap inicial (primer GET /me) */
  isLoading: boolean;
  /** user !== null && fetch inicial completado */
  isAuthenticated: boolean;
  /** user.rol === 'admin' */
  isAdmin: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (nombre: string, email: string, password: string) => Promise<void>;
  logout: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

const ME_QUERY_KEY = ['auth', 'me'] as const;

/**
 * Provider de autenticación.
 *
 * Bootstrap: en mount llama GET /me. Si retorna 200, hay sesión activa y el
 * user queda disponible. Si retorna 401, el interceptor axios dispara el
 * handler registrado y redirige a /login (excepto si ya estamos ahí).
 *
 * El JWT viaja exclusivamente en cookie httpOnly: este componente NUNCA
 * lee ni escribe el token. Solo trabaja con el shape de User.
 */
export function AuthProvider({ children }: { children: ReactNode }) {
  const router = useRouter();
  const pathname = usePathname();
  const queryClient = useQueryClient();

  // Mantener pathname y router en refs para que el handler 401 registrado en
  // el interceptor siempre vea el valor actual sin re-registrarse cada render.
  const pathnameRef = useRef(pathname);
  pathnameRef.current = pathname;

  // ── Query /me (bootstrap) ─────────────────────────────────────────────────
  const meQuery = useQuery({
    queryKey: ME_QUERY_KEY,
    queryFn: async (): Promise<User> => {
      const { data } = await apiClient.get<User>('/me');
      return data;
    },
    retry: false,
    staleTime: 5 * 60 * 1000,
    refetchOnWindowFocus: false,
    // Si el 401 interceptor seteó null, no queremos volver a llamar /me
    // hasta que el usuario haga login.
  });

  // ── 401 handler global ────────────────────────────────────────────────────
  useEffect(() => {
    setUnauthorizedHandler(() => {
      // Limpiar cualquier query cacheada (incluyendo /me)
      queryClient.setQueryData(ME_QUERY_KEY, null);
      if (pathnameRef.current !== '/login') {
        router.replace('/login');
      }
    });
    return () => setUnauthorizedHandler(null);
  }, [queryClient, router]);

  // ── Mutation login ────────────────────────────────────────────────────────
  const loginMutation = useMutation({
    mutationFn: async (creds: { email: string; password: string }) => {
      const { data } = await apiClient.post<LoginResponse>('/login', creds);
      return data;
    },
    onSuccess: (data) => {
      queryClient.setQueryData(ME_QUERY_KEY, data.user);
      router.replace('/dashboard');
    },
  });

  // ── Mutation register ─────────────────────────────────────────────────────
  // Tras un registro exitoso el backend hace auto-login (cookie httpOnly),
  // así que el flujo es idéntico al login: guardamos el user y vamos al dashboard.
  const registerMutation = useMutation({
    mutationFn: async (data: {
      nombre: string;
      email: string;
      password: string;
    }) => {
      const { data: res } = await apiClient.post<LoginResponse>('/register', data);
      return res;
    },
    onSuccess: (data) => {
      queryClient.setQueryData(ME_QUERY_KEY, data.user);
      router.replace('/dashboard');
    },
  });

  // ── Mutation logout ───────────────────────────────────────────────────────
  const logoutMutation = useMutation({
    mutationFn: async () => {
      await apiClient.post('/logout');
    },
    onSuccess: () => {
      queryClient.setQueryData(ME_QUERY_KEY, null);
      // Limpiar todo el caché para evitar fugas de datos entre sesiones
      queryClient.clear();
      router.replace('/login');
    },
    onError: () => {
      // Aunque el backend falle, limpiamos el estado local: la cookie
      // probablemente ya está rota o expirada de todos modos.
      queryClient.setQueryData(ME_QUERY_KEY, null);
      queryClient.clear();
      router.replace('/login');
    },
  });

  const login = useCallback(
    async (email: string, password: string) => {
      await loginMutation.mutateAsync({ email, password });
    },
    [loginMutation],
  );

  const register = useCallback(
    async (nombre: string, email: string, password: string) => {
      await registerMutation.mutateAsync({ nombre, email, password });
    },
    [registerMutation],
  );

  const logout = useCallback(async () => {
    await logoutMutation.mutateAsync();
  }, [logoutMutation]);

  // user es null si: query erroró (401), o data es explícitamente null (logout)
  const user: User | null = meQuery.isError
    ? null
    : ((meQuery.data as User | null | undefined) ?? null);

  // isLoading: solo es true durante el primer fetch antes de tener resultado
  const isLoading = meQuery.isLoading;

  const value: AuthContextValue = {
    user,
    isLoading,
    isAuthenticated: !isLoading && user !== null,
    isAdmin: user?.rol === 'admin',
    login,
    register,
    logout,
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

/**
 * Hook para acceder al AuthContext. Lanza si se usa fuera de AuthProvider.
 */
export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (ctx === undefined) {
    throw new Error('useAuth debe usarse dentro de <AuthProvider>');
  }
  return ctx;
}
