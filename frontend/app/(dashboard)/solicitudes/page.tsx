'use client';

import { useCallback, useMemo } from 'react';
import { useRouter, useSearchParams } from 'next/navigation';
import { AlertCircle } from 'lucide-react';

import { Pagination } from '@/components/solicitudes/Pagination';
import { SolicitudFilters } from '@/components/solicitudes/SolicitudFilters';
import { SolicitudesTable } from '@/components/solicitudes/SolicitudesTable';
import { StatusFilterChips } from '@/components/solicitudes/StatusFilterChips';
import { useSolicitudes } from '@/lib/api/solicitudes';
import { extractApiErrorMessage } from '@/lib/api/client';
import type { EstadoSolicitud, SolicitudesFilters } from '@/lib/api/types';

const DEFAULT_LIMIT = 25;
const VALID_ESTADOS: EstadoSolicitud[] = [
  'pendiente',
  'en_proceso',
  'completada',
  'rechazada',
];

function parseEstado(value: string | null): EstadoSolicitud | undefined {
  if (!value) return undefined;
  return VALID_ESTADOS.includes(value as EstadoSolicitud)
    ? (value as EstadoSolicitud)
    : undefined;
}

export default function SolicitudesPage() {
  const router = useRouter();
  const params = useSearchParams();

  // Filtros derivados del URL (fuente única de verdad)
  const filters: SolicitudesFilters = useMemo(
    () => ({
      estado: parseEstado(params.get('estado')),
      tipo: params.get('tipo') ?? undefined,
      q: params.get('q') ?? undefined,
      limit: Number(params.get('limit')) || DEFAULT_LIMIT,
      offset: Number(params.get('offset')) || 0,
    }),
    [params],
  );

  // Actualiza el URL con nuevos filtros (resetea offset al cambiar cualquier filtro)
  const updateFilters = useCallback(
    (changes: Partial<SolicitudesFilters>, options?: { keepOffset?: boolean }) => {
      const next: SolicitudesFilters = { ...filters, ...changes };
      if (!options?.keepOffset) next.offset = 0;

      const sp = new URLSearchParams();
      if (next.estado) sp.set('estado', next.estado);
      if (next.tipo) sp.set('tipo', next.tipo);
      if (next.q) sp.set('q', next.q);
      if (next.offset > 0) sp.set('offset', String(next.offset));
      if (next.limit !== DEFAULT_LIMIT) sp.set('limit', String(next.limit));

      const qs = sp.toString();
      router.replace(qs ? `/solicitudes?${qs}` : '/solicitudes', { scroll: false });
    },
    [filters, router],
  );

  const { data, isLoading, isError, error, refetch, isFetching } = useSolicitudes(filters);

  const total = data?.total ?? 0;
  const totalWithoutEstado =
    Object.values(data?.counts_por_estado ?? {}).reduce((sum, n) => sum + n, 0);
  const hasActiveFilters = Boolean(filters.estado || filters.tipo || filters.q);

  return (
    <div className="space-y-6">
      {/* Title row */}
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-[24px] font-bold tracking-tight text-dwn-ink sm:text-[26px]">
            Solicitudes
          </h1>
          <p className="mt-1 text-[13.5px] text-dwn-gray-2">
            Gestione las solicitudes recibidas por WhatsApp ·{' '}
            <span className="font-semibold text-dwn-ink-2 tabular-nums">{total}</span>{' '}
            {hasActiveFilters ? 'coinciden con los filtros' : 'en total'}
          </p>
        </div>
      </div>

      {/* Status chips */}
      {data && (
        <StatusFilterChips
          current={filters.estado}
          counts={data.counts_por_estado}
          total={totalWithoutEstado}
          onChange={(estado) => updateFilters({ estado })}
        />
      )}

      {/* Filter bar */}
      <SolicitudFilters
        q={filters.q ?? ''}
        tipo={filters.tipo}
        onChange={(changes) => updateFilters(changes)}
        onClear={() =>
          updateFilters({ q: undefined, tipo: undefined, estado: undefined })
        }
        hasActiveFilters={hasActiveFilters}
      />

      {/* Tabla / error / loading */}
      {isError ? (
        <div className="grid place-items-center rounded-md border border-dwn-danger-lt bg-white p-10 shadow-card">
          <div className="max-w-md space-y-3 text-center">
            <div className="mx-auto grid h-10 w-10 place-items-center rounded-full bg-dwn-danger-lt text-dwn-danger">
              <AlertCircle className="h-5 w-5" />
            </div>
            <p className="text-[14px] text-dwn-ink-2">{extractApiErrorMessage(error)}</p>
            <button
              type="button"
              onClick={() => void refetch()}
              className="inline-flex h-9 items-center rounded-md bg-dwn-green px-4 text-[13px] font-semibold text-white hover:bg-dwn-green-dk"
            >
              Reintentar
            </button>
          </div>
        </div>
      ) : (
        <SolicitudesTable
          items={data?.items ?? []}
          isLoading={isLoading || isFetching}
        />
      )}

      {/* Paginación */}
      {data && data.total > 0 && (
        <Pagination
          total={data.total}
          limit={data.limit}
          offset={data.offset}
          onOffsetChange={(offset) => updateFilters({ offset }, { keepOffset: true })}
        />
      )}
    </div>
  );
}
