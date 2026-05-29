'use client';

import Link from 'next/link';
import { ArrowRight } from 'lucide-react';

import { Badge } from '@/components/ui/badge';
import type { EstadoSolicitud, SolicitudResumen } from '@/lib/api/types';
import { formatMinutesAgo, shortRef } from '@/lib/utils/format';
import { cn } from '@/lib/utils';

const ESTADO_BADGE: Record<
  EstadoSolicitud,
  { variant: 'gold' | 'info' | 'success' | 'danger'; label: string }
> = {
  pendiente: { variant: 'gold', label: 'PENDIENTE' },
  en_proceso: { variant: 'info', label: 'EN PROCESO' },
  completada: { variant: 'success', label: 'COMPLETADA' },
  rechazada: { variant: 'danger', label: 'RECHAZADA' },
};

/**
 * Lista de las últimas 5 solicitudes con avatar + nombre + estado + tiempo.
 * Replica /frontend/design/02-dashboard.html sección "Últimas solicitudes".
 */
export function UltimasSolicitudes({ items }: { items: SolicitudResumen[] }) {
  return (
    <div className="rounded-md border border-dwn-gray-3 bg-white p-6 shadow-card">
      <div className="mb-1 flex items-start justify-between">
        <div>
          <h2 className="text-[16px] font-semibold text-dwn-ink">Últimas solicitudes</h2>
          <p className="mt-0.5 text-[13px] text-dwn-gray-2">
            Las 5 más recientes
          </p>
        </div>
        <Link
          href="/solicitudes"
          className="inline-flex items-center gap-1 text-[12.5px] font-semibold text-dwn-green hover:text-dwn-green-dk"
        >
          Ver todas <ArrowRight className="h-3.5 w-3.5" />
        </Link>
      </div>

      {items.length === 0 ? (
        <div className="mt-4 grid h-40 place-items-center text-[13px] text-dwn-gray-2">
          Aún no hay solicitudes registradas.
        </div>
      ) : (
        <ul className="mt-4 divide-y divide-dwn-gray-3">
          {items.map((sol) => (
            <SolicitudRow key={sol.id} sol={sol} />
          ))}
        </ul>
      )}
    </div>
  );
}

function SolicitudRow({ sol }: { sol: SolicitudResumen }) {
  const estado = ESTADO_BADGE[sol.estado] ?? ESTADO_BADGE.pendiente;
  return (
    <li className="flex items-center gap-3 py-3">
      <div
        className={cn(
          'grid h-10 w-10 shrink-0 place-items-center rounded-full bg-dwn-green text-[12.5px] font-semibold text-white',
        )}
        aria-hidden
      >
        {sol.iniciales}
      </div>
      <div className="min-w-0 flex-1">
        <div className="flex items-center gap-2">
          <div className="truncate text-[13.5px] font-semibold text-dwn-ink">
            {sol.nombre_display}
          </div>
          <Badge variant={estado.variant}>{estado.label}</Badge>
        </div>
        <div className="truncate text-[12px] text-dwn-gray-2">
          {sol.tipo} · #{shortRef('SOL', sol.id)} · {formatMinutesAgo(sol.minutos_atras)}
        </div>
      </div>
      <Link
        href={`/solicitudes/${sol.id}`}
        className="rounded p-1.5 text-dwn-gray-2 hover:bg-dwn-green-lt hover:text-dwn-green"
        aria-label={`Ver solicitud ${sol.nombre_display}`}
      >
        <ArrowRight className="h-4 w-4" />
      </Link>
    </li>
  );
}
