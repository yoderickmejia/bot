'use client';

import Link from 'next/link';
import { format, parseISO } from 'date-fns';
import { es } from 'date-fns/locale';
import { AlertCircle, ArrowLeft, Clock3, Loader2 } from 'lucide-react';

import { DocumentoSection } from '@/components/solicitudes/DocumentoSection';
import { EmpleadoCard } from '@/components/solicitudes/EmpleadoCard';
import { EstadoControl } from '@/components/solicitudes/EstadoControl';
import { useSolicitud } from '@/lib/api/solicitudes';
import { extractApiErrorMessage } from '@/lib/api/client';
import { formatMinutesAgo, shortRef } from '@/lib/utils/format';

export default function SolicitudDetailPage({
  params,
}: {
  params: { id: string };
}) {
  // Next.js 14: params es sync (en Next 15 sería Promise + React.use())
  const { id } = params;
  const { data, isLoading, isError, error, refetch } = useSolicitud(id);

  if (isLoading) return <DetailSkeleton />;

  if (isError) {
    return (
      <ErrorState message={extractApiErrorMessage(error)} onRetry={() => void refetch()} />
    );
  }

  if (!data) return null;

  const recibido = parseISO(data.creada_en);

  return (
    <div className="space-y-6">
      {/* ── Top section ──────────────────────────────────────────────────── */}
      <section className="rounded-md border border-dwn-gray-3 bg-white p-6 shadow-card">
        <div className="flex flex-wrap items-start justify-between gap-6">
          <div className="min-w-0">
            <Link
              href="/solicitudes"
              className="mb-3 inline-flex items-center gap-1.5 text-[12.5px] font-semibold text-dwn-gray-2 hover:text-dwn-green"
            >
              <ArrowLeft className="h-3.5 w-3.5" />
              Volver a solicitudes
            </Link>

            <div className="flex flex-wrap items-center gap-3">
              <span className="rounded bg-dwn-gold-lt px-2 py-0.5 text-[11px] font-semibold uppercase tracking-wider text-dwn-gold-dk">
                Solicitud · #{shortRef('SOL', data.id)}
              </span>
              <span className="text-[11.5px] text-dwn-gray-2">
                Recibida el{' '}
                {format(recibido, "d/MM/yyyy 'a las' hh:mm a", { locale: es })}
              </span>
            </div>

            <h1 className="mt-2 text-[24px] font-bold tracking-tight text-dwn-ink sm:text-[26px]">
              {data.tipo}
            </h1>

            <p className="mt-1 text-[13.5px] text-dwn-gray-2">
              Solicitada por{' '}
              <span className="font-semibold text-dwn-ink-2">
                {data.empleado?.nombre_display ?? `Cédula ${data.cedula}`}
              </span>{' '}
              · Cédula{' '}
              <span className="font-semibold tabular-nums text-dwn-ink-2">
                {data.cedula}
              </span>
              {data.empleado?.sucursal && (
                <>
                  {' '}
                  · <span className="text-dwn-ink-2">{data.empleado.sucursal}</span>
                </>
              )}
            </p>

            {data.descripcion && (
              <div className="mt-3 rounded-md border border-dwn-gray-3 bg-dwn-gray-4/60 p-3 text-[13px] text-dwn-ink-2">
                <span className="text-[11px] font-semibold uppercase tracking-wider text-dwn-gray-2">
                  Descripción
                </span>
                <p className="mt-1">{data.descripcion}</p>
              </div>
            )}
          </div>

          <div className="flex items-center gap-3">
            <EstadoControl solicitudId={data.id} estado={data.estado} />
          </div>
        </div>
      </section>

      {/* ── 2-col layout ────────────────────────────────────────────────── */}
      <section className="grid grid-cols-1 gap-6 xl:grid-cols-[1.6fr_1fr]">
        <div className="min-w-0 space-y-6">
          <EmpleadoCard
            empleado={data.empleado}
            solicitudesAnteriores={data.solicitudes_anteriores}
          />
          <DocumentoSection solicitud={data} />
        </div>

        <div className="min-w-0 space-y-6">
          <QuickStats solicitud={data} />
        </div>
      </section>
    </div>
  );
}

function QuickStats({
  solicitud,
}: {
  solicitud: {
    minutos_en_cola: number;
    solicitudes_anteriores: number;
    empleado: { fecha_ingreso: string | null } | null;
  };
}) {
  const antiguedad = solicitud.empleado?.fecha_ingreso
    ? formatAntiguedad(parseISO(solicitud.empleado.fecha_ingreso))
    : '—';

  return (
    <div className="rounded-md border border-dwn-gray-3 bg-white p-5 shadow-card">
      <div className="grid grid-cols-3 gap-4 text-center">
        <Stat label="Antigüedad" value={antiguedad} accent="ink" />
        <Stat
          label="Tiempo en cola"
          value={
            <span className="inline-flex items-center justify-center gap-1.5">
              <Clock3 className="h-4 w-4" />
              {formatMinutesAgo(solicitud.minutos_en_cola)}
            </span>
          }
          accent="gold"
          divider
        />
        <Stat
          label="Anteriores"
          value={solicitud.solicitudes_anteriores}
          accent="ink"
        />
      </div>
    </div>
  );
}

function Stat({
  label,
  value,
  accent,
  divider,
}: {
  label: string;
  value: React.ReactNode;
  accent: 'ink' | 'gold';
  divider?: boolean;
}) {
  return (
    <div className={divider ? 'border-x border-dwn-gray-3' : undefined}>
      <div className="text-[10.5px] font-semibold uppercase tracking-wider text-dwn-gray-2">
        {label}
      </div>
      <div
        className={`mt-1 text-[20px] font-bold leading-tight tabular-nums ${
          accent === 'gold' ? 'text-dwn-gold-dk' : 'text-dwn-ink'
        }`}
      >
        {value}
      </div>
    </div>
  );
}

function formatAntiguedad(fechaIngreso: Date): string {
  const now = new Date();
  let years = now.getFullYear() - fechaIngreso.getFullYear();
  let months = now.getMonth() - fechaIngreso.getMonth();
  if (months < 0) {
    years -= 1;
    months += 12;
  }
  if (years === 0 && months === 0) return '<1m';
  if (years === 0) return `${months}m`;
  if (months === 0) return `${years}a`;
  return `${years}a ${months}m`;
}

function DetailSkeleton() {
  return (
    <div className="space-y-6">
      <div className="rounded-md border border-dwn-gray-3 bg-white p-6 shadow-card">
        <div className="space-y-3">
          <div className="h-4 w-32 animate-pulse rounded bg-dwn-gray-3" />
          <div className="h-8 w-2/3 animate-pulse rounded bg-dwn-gray-3" />
          <div className="h-3 w-1/2 animate-pulse rounded bg-dwn-gray-3" />
        </div>
      </div>
      <div className="grid grid-cols-1 gap-6 xl:grid-cols-[1.6fr_1fr]">
        <div className="space-y-6">
          <div className="h-64 animate-pulse rounded-md border border-dwn-gray-3 bg-white" />
          <div className="h-80 animate-pulse rounded-md border border-dwn-gray-3 bg-white" />
        </div>
        <div className="h-24 animate-pulse rounded-md border border-dwn-gray-3 bg-white" />
      </div>
    </div>
  );
}

function ErrorState({ message, onRetry }: { message: string; onRetry: () => void }) {
  return (
    <div className="grid min-h-[400px] place-items-center">
      <div className="max-w-md space-y-4 rounded-md border border-dwn-danger-lt bg-white p-8 text-center shadow-card">
        <div className="mx-auto grid h-12 w-12 place-items-center rounded-full bg-dwn-danger-lt text-dwn-danger">
          <AlertCircle className="h-6 w-6" />
        </div>
        <div>
          <h2 className="text-[18px] font-semibold text-dwn-ink">
            No se pudo cargar la solicitud
          </h2>
          <p className="mt-1 text-[13px] text-dwn-gray-2">{message}</p>
        </div>
        <div className="flex items-center justify-center gap-2">
          <Link
            href="/solicitudes"
            className="inline-flex h-9 items-center gap-2 rounded-md border border-dwn-gray-3 bg-white px-4 text-[13px] font-semibold text-dwn-ink-2 hover:bg-dwn-gray-4"
          >
            <ArrowLeft className="h-3.5 w-3.5" /> Volver
          </Link>
          <button
            type="button"
            onClick={onRetry}
            className="inline-flex h-9 items-center gap-2 rounded-md bg-dwn-green px-4 text-[13px] font-semibold text-white hover:bg-dwn-green-dk"
          >
            <Loader2 className="h-3.5 w-3.5" /> Reintentar
          </button>
        </div>
      </div>
    </div>
  );
}
