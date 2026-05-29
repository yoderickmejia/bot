'use client';

import Link from 'next/link';
import { usePathname } from 'next/navigation';
import {
  Activity,
  FileText,
  LayoutDashboard,
  LogOut,
  MessageSquareText,
  type LucideIcon,
} from 'lucide-react';

import { useAuth } from '@/lib/auth/AuthContext';
import { cn } from '@/lib/utils';

interface NavItem {
  href: string;
  label: string;
  icon: LucideIcon;
}

const NAV_ITEMS: NavItem[] = [
  { href: '/dashboard', label: 'Dashboard', icon: LayoutDashboard },
  { href: '/solicitudes', label: 'Solicitudes', icon: FileText },
  { href: '/sesiones', label: 'Sesiones activas', icon: Activity },
  { href: '/conversaciones', label: 'Conversaciones', icon: MessageSquareText },
];

interface SidebarProps {
  /** Callback opcional invocado en cada navegación — usado en mobile para cerrar el drawer */
  onNavigate?: () => void;
}

/**
 * Sidebar del portal admin. Replica fielmente /frontend/design/02-dashboard.html.
 *
 * - Ancho fijo 244px
 * - Fondo dwn-green con acento gold de 3px arriba
 * - Items activos: fondo translúcido + barra gold de 3px a la izquierda
 * - Usado tanto en desktop (inline, lg+) como en mobile (dentro de Sheet via MobileNav)
 *
 * Los badges de contador (ej: "23" solicitudes pendientes) se conectarán a
 * datos reales en pasos posteriores cuando los queries existan.
 */
export function Sidebar({ onNavigate }: SidebarProps) {
  const pathname = usePathname();
  const { logout } = useAuth();

  const isActive = (href: string) =>
    pathname === href || pathname.startsWith(`${href}/`);

  return (
    <aside className="relative flex h-full w-[244px] shrink-0 flex-col bg-dwn-green text-white">
      {/* Acento gold superior */}
      <div className="absolute left-0 right-0 top-0 h-[3px] bg-dwn-gold" aria-hidden />

      {/* Brand */}
      <div className="flex items-center gap-3 px-5 pb-6 pt-7">
        <BrandLogoPlaceholder />
        <div className="leading-tight">
          <div className="text-[14px] font-bold tracking-tight">DOMINICAN</div>
          <div className="-mt-0.5 text-[14px] font-bold tracking-tight">WATCHMAN</div>
          <div className="mt-0.5 text-[9px] font-semibold uppercase tracking-[0.22em] text-dwn-gold">
            RHRobot
          </div>
        </div>
      </div>

      <div className="px-3">
        <div className="mb-4 h-px bg-white/10" />
      </div>

      {/* Navegación */}
      <nav className="flex flex-1 flex-col gap-1 px-3 text-[14px]">
        {NAV_ITEMS.map((item) => {
          const Icon = item.icon;
          const active = isActive(item.href);
          return (
            <Link
              key={item.href}
              href={item.href}
              onClick={onNavigate}
              className={cn(
                'relative flex items-center gap-3 rounded-md py-2.5 pl-4 pr-3 font-medium transition-colors',
                active
                  ? 'bg-white/[0.06] text-white'
                  : 'text-white/80 hover:bg-white/5 hover:text-white',
              )}
            >
              {active && (
                <span
                  className="absolute bottom-2 left-0 top-2 w-[3px] rounded-r-sm bg-dwn-gold"
                  aria-hidden
                />
              )}
              <Icon className="h-[18px] w-[18px]" aria-hidden />
              <span>{item.label}</span>
            </Link>
          );
        })}
      </nav>

      {/* Logout */}
      <div className="mt-2 p-3">
        <div className="mb-3 h-px bg-white/10" />
        <button
          type="button"
          onClick={() => {
            onNavigate?.();
            void logout();
          }}
          className="flex w-full items-center gap-3 rounded-md py-2.5 pl-4 pr-3 text-[14px] font-medium text-white/75 transition-colors hover:bg-white/5 hover:text-white"
        >
          <LogOut className="h-[18px] w-[18px]" aria-hidden />
          <span>Cerrar sesión</span>
        </button>
      </div>

      {/* Versión */}
      <div className="px-5 pb-5 text-[10.5px] font-medium uppercase tracking-wider text-white/40">
        v1.0.0
      </div>
    </aside>
  );
}

/**
 * Placeholder hasta tener el PNG oficial. Reemplazar por <Image src="/assets/dwn-logo.png" />
 * cuando esté disponible en frontend/public/assets/.
 */
function BrandLogoPlaceholder() {
  return (
    <div
      className="flex h-10 w-10 items-center justify-center rounded-full bg-white/10 ring-2 ring-dwn-gold"
      aria-label="Dominican Watchman National"
    >
      <span className="text-[9px] font-bold tracking-widest text-dwn-gold">DWN</span>
    </div>
  );
}
