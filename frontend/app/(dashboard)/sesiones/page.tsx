'use client';

import { useMemo, useState } from 'react';
import { AlertCircle } from 'lucide-react';

import { RevokeDialog } from '@/components/sesiones/RevokeDialog';
import { SesionesFilters } from '@/components/sesiones/SesionesFilters';
import { SesionesStats } from '@/components/sesiones/SesionesStats';
import { SesionesTable } from '@/components/sesiones/SesionesTable';
import {
  useSesiones,
  useSesionesLiveUpdates,
  type ListFilters,
} from '@/lib/api/sesiones';
import { extractApiErrorMessage } from '@/lib/api/client';
import { useAuth } from '@/lib/auth/AuthContext';
import type { SesionEnriched } from '@/lib/api/types';

type FiltroChip = 'todas' | 'autenticadas' | 'por_expirar';

export default function SesionesPage() {
  const { isAdmin } = useAuth();

  const [q, setQ] = useState('');
  const [filtro, setFiltro] = useState<FiltroChip>('todas');
  const [revoking, setRevoking] = useState<SesionEnriched | null>(null);

  const apiFilters: ListFilters = useMemo(
    () => ({
      q,
      solo_autenticadas: filtro === 'autenticadas',
      por_expirar: filtro === 'por_expirar',
    }),
    [q, filtro],
  );

  const { data, isLoading, isError, error, refetch, isFetching } =
    useSesiones(apiFilters);

  // Conectar al SSE para invalidar queries en vivo
  useSesionesLiveUpdates();

  return (
    <div className="space-y-6">
      {/* Title row */}
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-[24px] font-bold tracking-tight text-dwn-ink">
              Sesiones activas
            </h1>
            <span className="inline-flex items-center gap-1.5 rounded-full border border-dwn-green-lt bg-white px-2 py-0.5 text-[12px] font-semibold text-dwn-green">
              <span className="relative flex h-2 w-2">
                <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-dwn-green opacity-70" />
                <span className="relative inline-flex h-2 w-2 rounded-full bg-dwn-green" />
              </span>
              EN VIVO
            </span>
          </div>
          <p className="mt-1 text-[13.5px] text-dwn-gray-2">
            Conversaciones de WhatsApp en curso con el chatbot RHRobot ·{' '}
            <span className="font-semibold text-dwn-ink-2 tabular-nums">
              {data?.stats.activas_ahora ?? 0} sesiones activas
            </span>
          </p>
        </div>
      </div>

      {/* Mini stats */}
      {data && <SesionesStats stats={data.stats} />}

      {/* Filtros */}
      <SesionesFilters
        q={q}
        filtro={filtro}
        onChange={(changes) => {
          if (changes.q !== undefined) setQ(changes.q);
          if (changes.filtro !== undefined) setFiltro(changes.filtro);
        }}
        isFetching={isFetching}
        onRefresh={() => void refetch()}
      />

      {/* Tabla / error */}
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
        <SesionesTable
          items={data?.items ?? []}
          isLoading={isLoading}
          onRevoke={setRevoking}
          canRevoke={isAdmin}
        />
      )}

      <RevokeDialog sesion={revoking} onClose={() => setRevoking(null)} />
    </div>
  );
}
