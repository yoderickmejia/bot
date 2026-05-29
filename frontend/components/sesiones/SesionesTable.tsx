'use client';

import { useEffect, useState } from 'react';
import Link from 'next/link';
import { format, parseISO } from 'date-fns';
import { es } from 'date-fns/locale';
import { Activity, Ban, MessageSquareText, Timer } from 'lucide-react';

import type { SesionEnriched } from '@/lib/api/types';
import {
  formatCountdown,
  formatMinutesAgo,
  formatPhoneDominican,
} from '@/lib/utils/format';
import { cn } from '@/lib/utils';

interface SesionesTableProps {
  items: SesionEnriched[];
  isLoading?: boolean;
  onRevoke: (sesion: SesionEnriched) => void;
  canRevoke: boolean;
}

/**
 * Hook que devuelve `new Date()` actualizado cada `intervalMs`, para que los
 * timers de cuenta regresiva se rerenderen sin re-fetch.
 */
function useNow(intervalMs = 1000): Date {
  const [now, setNow] = useState(() => new Date());
  useEffect(() => {
    const t = setInterval(() => setNow(new Date()), intervalMs);
    return () => clearInterval(t);
  }, [intervalMs]);
  return now;
}

export function SesionesTable({
  items,
  isLoading,
  onRevoke,
  canRevoke,
}: SesionesTableProps) {
  const now = useNow();

  if (isLoading && items.length === 0) return <TableSkeleton />;

  if (items.length === 0) {
    return (
      <div className="grid place-items-center rounded-md border border-dwn-gray-3 bg-white py-16 text-center shadow-card">
        <Activity className="mb-3 h-8 w-8 text-dwn-gray-2" />
        <h3 className="text-[15px] font-semibold text-dwn-ink">
          No hay sesiones activas
        </h3>
        <p className="mt-1 text-[13px] text-dwn-gray-2">
          Las sesiones aparecerán acá apenas un empleado escriba al bot.
        </p>
      </div>
    );
  }

  return (
    <div className="overflow-hidden rounded-md border border-dwn-gray-3 bg-white shadow-card">
      <div className="overflow-x-auto">
        <table className="min-w-full text-[13px]">
          <thead className="bg-dwn-gray-4 text-dwn-green">
            <tr className="border-b border-dwn-gray-3 text-left">
              <Th className="w-12 pl-5" />
              <Th>Teléfono</Th>
              <Th>Empleado</Th>
              <Th className="hidden lg:table-cell">Cédula</Th>
              <Th className="hidden md:table-cell">Inicio</Th>
              <Th className="hidden xl:table-cell">Último mensaje</Th>
              <Th>Expira en</Th>
              <Th className="pr-5 text-right">Acciones</Th>
            </tr>
          </thead>
          <tbody className="divide-y divide-dwn-gray-3 text-dwn-ink-2">
            {items.map((s) => (
              <Row
                key={s.id}
                sesion={s}
                now={now}
                onRevoke={onRevoke}
                canRevoke={canRevoke}
              />
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

function Th({
  children,
  className,
}: {
  children?: React.ReactNode;
  className?: string;
}) {
  return (
    <th
      className={cn(
        'px-3 py-3 text-[11.5px] font-semibold uppercase tracking-wide',
        className,
      )}
    >
      {children}
    </th>
  );
}

function Row({
  sesion,
  now,
  onRevoke,
  canRevoke,
}: {
  sesion: SesionEnriched;
  now: Date;
  onRevoke: (sesion: SesionEnriched) => void;
  canRevoke: boolean;
}) {
  const expiraEn = parseISO(sesion.expira_en);
  const secondsLeft = Math.max(0, Math.floor((expiraEn.getTime() - now.getTime()) / 1000));
  const porExpirar = secondsLeft < 5 * 60 && secondsLeft > 0;
  const expirada = secondsLeft === 0;
  const ultimoMs = parseISO(sesion.ultimo_mensaje).getTime();
  const ultimoMin = Math.floor((now.getTime() - ultimoMs) / 60_000);

  return (
    <tr className="transition-colors hover:bg-dwn-green-lt/40">
      <td className="py-3 pl-5">
        <span className="relative flex h-2.5 w-2.5">
          {!expirada && (
            <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-dwn-green opacity-70" />
          )}
          <span
            className={cn(
              'relative inline-flex h-2.5 w-2.5 rounded-full',
              expirada ? 'bg-dwn-gray-3' : 'bg-dwn-green',
            )}
          />
        </span>
      </td>
      <td className="px-3 py-3 font-semibold tabular-nums text-dwn-ink">
        {formatPhoneDominican(sesion.telefono_whatsapp)}
      </td>
      <td className="px-3 py-3">
        <div className="flex items-center gap-2.5">
          <div
            className="grid h-7 w-7 shrink-0 place-items-center rounded-full bg-dwn-green text-[10.5px] font-semibold text-white"
            aria-hidden
          >
            {sesion.empleado?.iniciales ?? '—'}
          </div>
          <div className="min-w-0 leading-tight">
            <div className="truncate font-semibold text-dwn-ink">
              {sesion.empleado?.nombre_display ?? (
                <span className="text-dwn-gray-2">
                  {sesion.autenticado ? 'Sin datos' : `Sin autenticar (${sesion.paso})`}
                </span>
              )}
            </div>
            <div className="truncate text-[11.5px] text-dwn-gray-2">
              {sesion.empleado?.cargo ?? '—'}
            </div>
          </div>
        </div>
      </td>
      <td className="hidden px-3 py-3 tabular-nums lg:table-cell">
        {sesion.cedula ?? '—'}
      </td>
      <td className="hidden px-3 py-3 tabular-nums text-dwn-gray-2 md:table-cell">
        {format(parseISO(sesion.creada_en), 'HH:mm', { locale: es })}
        {' · '}
        {formatMinutesAgo(Math.floor((now.getTime() - parseISO(sesion.creada_en).getTime()) / 60_000))}
      </td>
      <td className="hidden px-3 py-3 xl:table-cell">
        {sesion.ultimo_mensaje_preview ? (
          <>
            <div className="max-w-[260px] truncate text-dwn-ink-2">
              {sesion.ultimo_mensaje_rol === 'bot' && (
                <span className="mr-1 text-[10.5px] font-bold uppercase text-dwn-green">
                  Bot:
                </span>
              )}
              &quot;{sesion.ultimo_mensaje_preview}&quot;
            </div>
            <div className="text-[11.5px] text-dwn-gray-2">
              hace {formatMinutesAgo(ultimoMin)}
            </div>
          </>
        ) : (
          <span className="text-dwn-gray-2">Sin mensajes</span>
        )}
      </td>
      <td className="px-3 py-3">
        <span
          className={cn(
            'inline-flex items-center gap-1.5 rounded px-2 py-1 text-[12px] font-bold tabular-nums',
            expirada
              ? 'bg-dwn-gray-3 text-dwn-gray-2'
              : porExpirar
                ? 'bg-dwn-danger-lt text-dwn-danger'
                : 'bg-dwn-green-lt text-dwn-green',
          )}
        >
          <Timer className="h-3.5 w-3.5" />
          {expirada ? 'Expirada' : formatCountdown(secondsLeft)}
        </span>
      </td>
      <td className="px-3 py-3 pr-5 text-right">
        <div className="inline-flex items-center gap-1">
          {sesion.cedula && (
            <Link
              href={`/conversaciones?cedula=${encodeURIComponent(sesion.cedula)}`}
              className="inline-flex h-8 items-center gap-1.5 whitespace-nowrap rounded-md border border-dwn-green px-3 text-[12px] font-semibold text-dwn-green hover:bg-dwn-green hover:text-white"
            >
              <MessageSquareText className="h-3.5 w-3.5" />
              Ver chat
            </Link>
          )}
          {canRevoke && (
            <button
              type="button"
              onClick={() => onRevoke(sesion)}
              className={cn(
                'inline-flex h-8 items-center gap-1.5 rounded-md px-3 text-[12px] font-semibold',
                porExpirar
                  ? 'bg-dwn-danger text-white hover:brightness-110'
                  : 'border border-dwn-danger/30 bg-white text-dwn-danger hover:bg-dwn-danger hover:text-white',
              )}
            >
              <Ban className="h-3.5 w-3.5" />
              Revocar
            </button>
          )}
        </div>
      </td>
    </tr>
  );
}

function TableSkeleton() {
  return (
    <div className="overflow-hidden rounded-md border border-dwn-gray-3 bg-white shadow-card">
      <div className="space-y-2 p-4">
        {Array.from({ length: 5 }).map((_, i) => (
          <div key={i} className="flex items-center gap-3 py-2">
            <div className="h-2.5 w-2.5 animate-pulse rounded-full bg-dwn-gray-3" />
            <div className="h-7 w-7 animate-pulse rounded-full bg-dwn-gray-3" />
            <div className="flex-1 space-y-2">
              <div className="h-4 w-1/3 animate-pulse rounded bg-dwn-gray-3" />
              <div className="h-3 w-1/4 animate-pulse rounded bg-dwn-gray-3" />
            </div>
            <div className="h-7 w-16 animate-pulse rounded bg-dwn-gray-3" />
          </div>
        ))}
      </div>
    </div>
  );
}
