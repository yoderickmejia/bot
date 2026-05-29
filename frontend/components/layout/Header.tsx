'use client';

import { usePathname } from 'next/navigation';
import { Bell, ChevronRight, Home, Menu, Search } from 'lucide-react';

import { Badge } from '@/components/ui/badge';
import { useAuth } from '@/lib/auth/AuthContext';
import { cn } from '@/lib/utils';

interface HeaderProps {
  /** Callback para abrir el drawer mobile (botón hamburger) */
  onMenuClick?: () => void;
}

const PAGE_LABELS: Record<string, string> = {
  '/dashboard': 'Dashboard',
  '/solicitudes': 'Solicitudes',
  '/sesiones': 'Sesiones activas',
  '/conversaciones': 'Conversaciones',
};

function getInitials(nombre: string): string {
  const parts = nombre.trim().split(/\s+/).filter(Boolean);
  if (parts.length === 0) return '—';
  if (parts.length === 1) return parts[0]!.slice(0, 2).toUpperCase();
  return ((parts[0]?.[0] ?? '') + (parts[1]?.[0] ?? '')).toUpperCase();
}

function getPageLabel(pathname: string): string {
  const match = Object.keys(PAGE_LABELS).find(
    (p) => pathname === p || pathname.startsWith(`${p}/`),
  );
  return match ? (PAGE_LABELS[match] ?? 'Portal') : 'Portal';
}

/**
 * Header del portal admin. Replica /frontend/design/02-dashboard.html (sección header).
 *
 * Responsive:
 *  - <lg (1024px): muestra botón hamburger para abrir el drawer
 *  - <sm (640px): oculta breadcrumb, oculta nombre/rol del usuario
 *  - <md (768px): oculta el campo de búsqueda
 *
 * Notas:
 *  - Search es visual por ahora; se cableará en una iteración posterior
 *  - El indicador de notificaciones es visual por ahora
 *  - Logout vive en el Sidebar (no hay dropdown en el avatar todavía)
 */
export function Header({ onMenuClick }: HeaderProps) {
  const pathname = usePathname();
  const { user } = useAuth();

  const label = getPageLabel(pathname);

  return (
    <header className="flex h-16 items-center gap-3 border-b border-dwn-gray-3 bg-white px-4 sm:px-6 lg:gap-6 lg:px-8">
      {/* Hamburger — solo mobile */}
      <button
        type="button"
        onClick={onMenuClick}
        className="grid h-10 w-10 place-items-center rounded-md text-dwn-ink-2 hover:bg-dwn-gray-4 lg:hidden"
        aria-label="Abrir menú de navegación"
      >
        <Menu className="h-5 w-5" />
      </button>

      {/* Breadcrumb — sm+ */}
      <nav
        className="hidden items-center gap-2 text-[13.5px] text-dwn-gray-2 sm:flex"
        aria-label="Breadcrumb"
      >
        <Home className="h-4 w-4" aria-hidden />
        <span>Portal RHRobot</span>
        <ChevronRight className="h-3.5 w-3.5" aria-hidden />
        <span className="font-semibold text-dwn-ink">{label}</span>
      </nav>

      {/* Page title — solo en mobile cuando breadcrumb está oculto */}
      <h1 className="truncate text-[15px] font-semibold text-dwn-ink sm:hidden">
        {label}
      </h1>

      {/* Search — md+ */}
      <div className="ml-auto hidden h-9 w-[280px] items-center gap-2 rounded-md border border-dwn-gray-3 bg-dwn-gray-4/60 px-3 md:flex">
        <Search className="h-4 w-4 shrink-0 text-dwn-gray-2" aria-hidden />
        <input
          type="search"
          placeholder="Buscar empleado, cédula, solicitud…"
          className="w-full bg-transparent text-[13.5px] text-dwn-ink placeholder:text-dwn-gray-2/80 focus:outline-none"
          aria-label="Búsqueda global"
        />
        <kbd
          className="hidden items-center rounded border border-dwn-gray-3 bg-white px-1.5 py-0.5 text-[11px] text-dwn-gray-2 lg:inline-flex"
          aria-hidden
        >
          ⌘K
        </kbd>
      </div>

      {/* Notificaciones */}
      <button
        type="button"
        className={cn(
          'relative grid h-9 w-9 place-items-center rounded-md text-dwn-ink-2 hover:bg-dwn-gray-4',
          // Cuando search está oculto (<md), notificaciones empuja al margen derecho
          'md:ml-0',
          'ml-auto md:ml-0',
        )}
        aria-label="Notificaciones"
      >
        <Bell className="h-[18px] w-[18px]" aria-hidden />
        <span
          className="absolute right-1.5 top-1.5 h-2 w-2 rounded-full bg-dwn-gold ring-2 ring-white"
          aria-hidden
        />
      </button>

      {/* User */}
      <div className="flex items-center gap-3 border-l border-dwn-gray-3 pl-3">
        <div className="hidden text-right leading-tight sm:block">
          <div className="text-[13.5px] font-semibold text-dwn-ink">
            {user?.nombre ?? '—'}
          </div>
          <div className="flex items-center justify-end gap-1.5 text-[11.5px] text-dwn-gray-2">
            <Badge variant={user?.rol === 'admin' ? 'admin' : 'viewer'}>
              {user?.rol.toUpperCase() ?? '...'}
            </Badge>
          </div>
        </div>
        <div
          className="grid h-9 w-9 place-items-center rounded-full bg-dwn-green text-[13px] font-semibold text-white ring-2 ring-dwn-gold"
          aria-label={user?.nombre ? `Sesión de ${user.nombre}` : 'Usuario'}
        >
          {user ? getInitials(user.nombre) : '—'}
        </div>
      </div>
    </header>
  );
}
