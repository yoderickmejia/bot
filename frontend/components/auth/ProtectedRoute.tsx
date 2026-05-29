'use client';

import { useEffect, type ReactNode } from 'react';
import { useRouter } from 'next/navigation';
import { Loader2 } from 'lucide-react';

import { useAuth } from '@/lib/auth/AuthContext';

interface ProtectedRouteProps {
  children: ReactNode;
  /** Si se especifica, solo usuarios con ese rol pueden acceder. */
  requireRole?: 'admin' | 'viewer';
}

/**
 * Wrapper de página que exige sesión activa.
 *
 * Si todavía estamos cargando /me → muestra spinner.
 * Si no hay sesión → redirige a /login.
 * Si requireRole='admin' y el user es 'viewer' → redirige a /dashboard.
 *
 * La verificación de seguridad real ocurre en el backend (cada endpoint
 * usa require_role). Este wrapper es solo UX: evita renderizar páginas
 * que el usuario no puede usar y reduce flicker.
 */
export function ProtectedRoute({ children, requireRole }: ProtectedRouteProps) {
  const router = useRouter();
  const { user, isLoading, isAuthenticated } = useAuth();

  useEffect(() => {
    if (isLoading) return;
    if (!isAuthenticated) {
      router.replace('/login');
      return;
    }
    if (requireRole === 'admin' && user?.rol !== 'admin') {
      router.replace('/dashboard');
    }
  }, [isLoading, isAuthenticated, user, requireRole, router]);

  if (isLoading) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-dwn-gray-4">
        <Loader2 className="h-8 w-8 animate-spin text-dwn-green" aria-label="Cargando" />
      </div>
    );
  }

  if (!isAuthenticated) return null;
  if (requireRole === 'admin' && user?.rol !== 'admin') return null;

  return <>{children}</>;
}
