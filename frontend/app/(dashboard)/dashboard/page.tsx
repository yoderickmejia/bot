'use client';

import Link from 'next/link';
import { useEffect, useState } from 'react';
import { AlertCircle, ArrowRight, FileText } from 'lucide-react';

import { DashboardSkeleton } from '@/components/dashboard/DashboardSkeleton';
import { KPIGrid } from '@/components/dashboard/KPICards';
import { SolicitudesPorTipoChart } from '@/components/dashboard/SolicitudesPorTipoChart';
import { SucursalesGrid } from '@/components/dashboard/SucursalesGrid';
import { UltimasSolicitudes } from '@/components/dashboard/UltimasSolicitudes';
import { useDashboard } from '@/lib/api/dashboard';
import { useAuth } from '@/lib/auth/AuthContext';
import { extractApiErrorMessage } from '@/lib/api/client';
import { formatDateLong, formatTime12h, getGreeting } from '@/lib/utils/format';

const OFICINA = 'Oficina Principal · Santo Domingo';

export default function DashboardPage() {
  const { user } = useAuth();
  const { data, isLoading, isError, error, refetch } = useDashboard();

  // Reloj que se actualiza cada minuto para mantener fresca la línea de fecha
  const [now, setNow] = useState<Date>(() => new Date());
  useEffect(() => {
    const t = setInterval(() => setNow(new Date()), 60_000);
    return () => clearInterval(t);
  }, []);

  if (isLoading) return <DashboardSkeleton />;

  if (isError) {
    return (
      <DashboardError
        message={extractApiErrorMessage(error)}
        onRetry={() => void refetch()}
      />
    );
  }

  if (!data) return null;

  // Nombre corto del admin: primer nombre solamente
  const firstName = user?.nombre.split(/\s+/)[0] ?? '';

  return (
    <div className="space-y-6">
      {/* ── Title row ────────────────────────────────────────────────────── */}
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <div className="mb-2 flex items-center gap-3">
            <div className="h-px w-8 bg-dwn-gold" />
            <span className="text-[11px] font-semibold uppercase tracking-[0.22em] text-dwn-gold-dk">
              Resumen general
            </span>
          </div>
          <h1 className="text-[24px] font-bold tracking-tight text-dwn-ink sm:text-[26px]">
            {getGreeting()}
            {firstName && `, ${firstName}`}
          </h1>
          <p className="mt-1 text-[13px] text-dwn-gray-2 sm:text-[14px]">
            {formatDateLong(now)} · {formatTime12h(now)} · {OFICINA}
          </p>
        </div>

        <div className="flex items-center gap-2">
          <Link
            href="/solicitudes"
            className="inline-flex h-10 items-center gap-2 rounded-md bg-dwn-green px-4 text-[13px] font-semibold text-white shadow-card hover:bg-dwn-green-dk"
          >
            <FileText className="h-4 w-4" />
            Ver solicitudes
            <ArrowRight className="h-3.5 w-3.5" />
          </Link>
        </div>
      </div>

      {/* ── KPIs ─────────────────────────────────────────────────────────── */}
      <KPIGrid kpis={data.kpis} />

      {/* ── Chart + Últimas 5 ────────────────────────────────────────────── */}
      <section className="grid grid-cols-1 gap-5 xl:grid-cols-[1.6fr_1fr]">
        <SolicitudesPorTipoChart data={data.solicitudes_por_tipo} />
        <UltimasSolicitudes items={data.ultimas_solicitudes} />
      </section>

      {/* ── Sucursales ───────────────────────────────────────────────────── */}
      <SucursalesGrid
        sucursales={data.sucursales}
        disponible={data.sucursales_disponibles}
      />
    </div>
  );
}

function DashboardError({
  message,
  onRetry,
}: {
  message: string;
  onRetry: () => void;
}) {
  return (
    <div className="grid min-h-[400px] place-items-center">
      <div className="max-w-md space-y-4 rounded-md border border-dwn-danger-lt bg-white p-8 text-center shadow-card">
        <div className="mx-auto grid h-12 w-12 place-items-center rounded-full bg-dwn-danger-lt text-dwn-danger">
          <AlertCircle className="h-6 w-6" />
        </div>
        <div>
          <h2 className="text-[18px] font-semibold text-dwn-ink">
            No se pudo cargar el dashboard
          </h2>
          <p className="mt-1 text-[13px] text-dwn-gray-2">{message}</p>
        </div>
        <button
          type="button"
          onClick={onRetry}
          className="inline-flex h-9 items-center gap-2 rounded-md bg-dwn-green px-4 text-[13px] font-semibold text-white hover:bg-dwn-green-dk"
        >
          Reintentar
        </button>
      </div>
    </div>
  );
}
