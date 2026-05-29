'use client';

import { useEffect } from 'react';
import { useRouter } from 'next/navigation';
import {
  FileCheck2,
  LifeBuoy,
  Loader2,
  MessageSquareText,
  ShieldCheck,
} from 'lucide-react';

import { LoginForm } from '@/components/auth/LoginForm';
import { useAuth } from '@/lib/auth/AuthContext';

/**
 * Página de login. Layout de dos columnas:
 *  - Izquierda (oculta en mobile/tablet): panel institucional verde con
 *    el logo de Dominican Watchman, mensaje corporativo y features clave.
 *  - Derecha: formulario de login (componente LoginForm).
 *
 * Replicación fiel del diseño /frontend/design/01-login.html.
 */
export default function LoginPage() {
  const router = useRouter();
  const { isAuthenticated, isLoading } = useAuth();

  // Si ya hay sesión activa, saltar al dashboard
  useEffect(() => {
    if (!isLoading && isAuthenticated) {
      router.replace('/dashboard');
    }
  }, [isLoading, isAuthenticated, router]);

  if (isLoading) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-white">
        <Loader2 className="h-8 w-8 animate-spin text-dwn-green" />
      </div>
    );
  }

  return (
    <main className="grid min-h-screen grid-cols-1 lg:grid-cols-[1.1fr_1fr]">
      {/* ── PANEL IZQUIERDO (institucional) ── */}
      <aside className="relative hidden flex-col justify-between overflow-hidden bg-dwn-green text-white lg:flex">
        {/* Capas decorativas: patrón de puntos + viñeta gold */}
        <div
          className="absolute inset-0"
          style={{
            backgroundImage:
              'radial-gradient(rgba(255,255,255,0.07) 1.5px, transparent 1.5px)',
            backgroundSize: '22px 22px',
          }}
          aria-hidden
        />
        <div
          className="absolute inset-0"
          style={{
            backgroundImage:
              'radial-gradient(ellipse 60% 50% at 50% 45%, rgba(255,182,18,0.10), transparent 70%)',
          }}
          aria-hidden
        />
        <div className="absolute left-0 right-0 top-0 h-[3px] bg-dwn-gold" aria-hidden />

        {/* Logo + wordmark */}
        <header className="relative z-10 px-14 pt-12">
          <div className="flex items-center gap-4">
            <BrandLogoPlaceholder size={64} />
            <div className="leading-tight">
              <div className="text-[20px] font-bold leading-[1.05] tracking-tight text-white">
                DOMINICAN
              </div>
              <div className="text-[20px] font-bold leading-[1.05] tracking-tight text-white">
                WATCHMAN
              </div>
              <div className="mt-1.5 text-[10px] font-semibold uppercase tracking-[0.22em] text-dwn-gold">
                National
              </div>
            </div>
          </div>
        </header>

        {/* Mensaje institucional + features */}
        <section className="relative z-10 px-14">
          <div className="max-w-md">
            <div className="mb-6 flex items-center gap-3">
              <div className="h-px w-10 bg-dwn-gold" />
              <span className="text-[11px] font-semibold uppercase tracking-[0.22em] text-dwn-gold">
                Portal RHRobot
              </span>
            </div>
            <h1 className="text-4xl font-bold leading-tight tracking-tight">
              Gestión de solicitudes
              <br />
              <span className="text-dwn-gold">de Recursos Humanos</span>
            </h1>
            <p className="mt-5 max-w-sm text-[15px] leading-relaxed text-white/75">
              Panel administrativo para el equipo de RRHH de Dominican Watchman
              National. Atienda solicitudes de empleados, audite conversaciones y emita
              documentos con respaldo institucional.
            </p>

            <ul className="mt-10 grid grid-cols-1 gap-4 text-sm">
              <FeatureItem
                icon={<ShieldCheck className="h-4 w-4 text-dwn-gold" />}
                title="Acceso seguro y auditado"
                description="Cada acción queda registrada en bitácora."
              />
              <FeatureItem
                icon={<FileCheck2 className="h-4 w-4 text-dwn-gold" />}
                title="Emisión de constancias y recibos"
                description="Envío directo al empleado por WhatsApp."
              />
              <FeatureItem
                icon={<MessageSquareText className="h-4 w-4 text-dwn-gold" />}
                title="Trazabilidad de conversaciones"
                description="Consulta histórica por cédula del empleado."
              />
            </ul>
          </div>
        </section>

        <footer className="relative z-10 flex items-center justify-between px-14 pb-10 text-[12px] text-white/55">
          <div>© 2026 Dominican Watchman National · Todos los derechos reservados</div>
          <div>v1.0.0</div>
        </footer>
      </aside>

      {/* ── PANEL DERECHO (formulario) ── */}
      <section className="relative flex flex-col bg-white">
        {/* Barra superior */}
        <div className="flex items-center justify-between px-6 pt-7 sm:px-10 lg:px-14">
          {/* Logo compacto solo en mobile */}
          <div className="flex items-center gap-2 lg:hidden">
            <BrandLogoPlaceholder size={32} variant="dark" />
            <span className="text-[12px] font-bold uppercase tracking-wider text-dwn-green">
              Dominican Watchman
            </span>
          </div>
          <div className="ml-auto flex items-center gap-2 text-[13px] text-dwn-gray-2">
            <LifeBuoy className="h-4 w-4" />
            <span className="hidden sm:inline">¿Necesita ayuda?</span>
            <a
              href="mailto:soporte.ti@dwn.com.do"
              className="font-semibold text-dwn-green hover:text-dwn-green-dk"
            >
              Contactar a TI
            </a>
          </div>
        </div>

        <div className="grid flex-1 place-items-center px-6 py-10 sm:px-10 lg:px-14">
          <LoginForm />
        </div>

        <footer className="px-6 pb-8 text-[12px] text-dwn-gray-2 sm:px-10 lg:hidden">
          © 2026 Dominican Watchman National
        </footer>
      </section>
    </main>
  );
}

/**
 * Placeholder del logo hasta que se provea el PNG oficial en
 * /public/assets/dwn-logo.png. Cuando exista, reemplazar este componente
 * por <Image src="/assets/dwn-logo.png" ... />.
 */
function BrandLogoPlaceholder({
  size,
  variant = 'light',
}: {
  size: number;
  variant?: 'light' | 'dark';
}) {
  const bg = variant === 'light' ? 'bg-white/10' : 'bg-dwn-green';
  const text = variant === 'light' ? 'text-dwn-gold' : 'text-white';
  return (
    <div
      className={`flex items-center justify-center rounded-full ring-2 ring-dwn-gold ${bg}`}
      style={{ height: size, width: size }}
      aria-label="Dominican Watchman National"
    >
      <span
        className={`font-bold tracking-widest ${text}`}
        style={{ fontSize: size * 0.22 }}
      >
        DWN
      </span>
    </div>
  );
}

function FeatureItem({
  icon,
  title,
  description,
}: {
  icon: React.ReactNode;
  title: string;
  description: string;
}) {
  return (
    <li className="flex items-start gap-3">
      <span className="mt-0.5 inline-flex h-7 w-7 items-center justify-center rounded-md bg-white/10 ring-1 ring-white/15">
        {icon}
      </span>
      <div>
        <div className="font-semibold text-white">{title}</div>
        <div className="text-[13px] text-white/65">{description}</div>
      </div>
    </li>
  );
}
