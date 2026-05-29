'use client';

import type { EstadoSolicitud } from '@/lib/api/types';
import { cn } from '@/lib/utils';

interface StatusFilterChipsProps {
  current: EstadoSolicitud | undefined;
  counts: Record<string, number>;
  total: number;
  onChange: (estado: EstadoSolicitud | undefined) => void;
}

const ESTADOS: { estado: EstadoSolicitud; label: string; dot: string; bg: string; text: string; border: string; active: string }[] = [
  {
    estado: 'pendiente',
    label: 'Pendientes',
    dot: 'bg-dwn-gold',
    bg: 'bg-dwn-gold-lt hover:brightness-95',
    text: 'text-dwn-gold-dk',
    border: 'border-dwn-gold-lt',
    active: 'ring-2 ring-dwn-gold-dk/40',
  },
  {
    estado: 'en_proceso',
    label: 'En proceso',
    dot: 'bg-dwn-info',
    bg: 'bg-dwn-info-lt hover:brightness-95',
    text: 'text-dwn-info',
    border: 'border-dwn-info-lt',
    active: 'ring-2 ring-dwn-info/40',
  },
  {
    estado: 'completada',
    label: 'Completadas',
    dot: 'bg-dwn-green',
    bg: 'bg-dwn-green-lt hover:brightness-95',
    text: 'text-dwn-green',
    border: 'border-dwn-green-lt',
    active: 'ring-2 ring-dwn-green/40',
  },
  {
    estado: 'rechazada',
    label: 'Rechazadas',
    dot: 'bg-dwn-danger',
    bg: 'bg-dwn-danger-lt hover:brightness-95',
    text: 'text-dwn-danger',
    border: 'border-dwn-danger-lt',
    active: 'ring-2 ring-dwn-danger/40',
  },
];

/**
 * Chips horizontales que filtran el listado por estado.
 * El chip "Todas" deselecciona el filtro de estado.
 */
export function StatusFilterChips({
  current,
  counts,
  total,
  onChange,
}: StatusFilterChipsProps) {
  return (
    <div className="flex flex-wrap items-center gap-2">
      <button
        type="button"
        onClick={() => onChange(undefined)}
        className={cn(
          'inline-flex h-8 items-center gap-2 rounded-full bg-dwn-ink px-3 text-[12.5px] font-semibold text-white transition-all hover:brightness-110',
          current === undefined && 'ring-2 ring-dwn-ink/40',
        )}
      >
        Todas
        <span className="rounded bg-white/20 px-1.5 text-[11px]">{total}</span>
      </button>
      {ESTADOS.map((cfg) => {
        const active = current === cfg.estado;
        return (
          <button
            key={cfg.estado}
            type="button"
            onClick={() => onChange(active ? undefined : cfg.estado)}
            className={cn(
              'inline-flex h-8 items-center gap-2 rounded-full border px-3 text-[12.5px] font-semibold transition-all',
              cfg.bg,
              cfg.text,
              cfg.border,
              active && cfg.active,
            )}
          >
            <span className={cn('h-2 w-2 rounded-full', cfg.dot)} />
            {cfg.label}
            <span className="rounded bg-white/70 px-1.5 text-[11px]">
              {counts[cfg.estado] ?? 0}
            </span>
          </button>
        );
      })}
    </div>
  );
}
