'use client';

import type { EstadoSolicitud } from '@/lib/api/types';
import { cn } from '@/lib/utils';

const ESTADO_CONFIG: Record<
  EstadoSolicitud,
  {
    label: string;
    classes: string;
    dot: string;
  }
> = {
  pendiente: {
    label: 'PENDIENTE',
    classes: 'text-dwn-gold-dk bg-dwn-gold-lt',
    dot: 'bg-dwn-gold',
  },
  en_proceso: {
    label: 'EN PROCESO',
    classes: 'text-dwn-info bg-dwn-info-lt',
    dot: 'bg-dwn-info',
  },
  completada: {
    label: 'COMPLETADA',
    classes: 'text-dwn-green bg-dwn-green-lt',
    dot: 'bg-dwn-green',
  },
  rechazada: {
    label: 'RECHAZADA',
    classes: 'text-dwn-danger bg-dwn-danger-lt',
    dot: 'bg-dwn-danger',
  },
};

interface StatusBadgeProps {
  estado: EstadoSolicitud | string;
  size?: 'sm' | 'md';
  withDot?: boolean;
}

/**
 * Badge de estado de solicitud con punto opcional y dos tamaños.
 */
export function StatusBadge({ estado, size = 'sm', withDot = true }: StatusBadgeProps) {
  const config = ESTADO_CONFIG[estado as EstadoSolicitud] ?? {
    label: estado.toUpperCase(),
    classes: 'text-dwn-gray-2 bg-dwn-gray-4',
    dot: 'bg-dwn-gray-2',
  };

  const sizeClasses =
    size === 'md'
      ? 'text-[12.5px] px-2 py-1 tracking-wide'
      : 'text-[11px] px-2 py-1 tracking-wide';

  return (
    <span
      className={cn(
        'inline-flex items-center gap-1.5 rounded font-semibold',
        sizeClasses,
        config.classes,
      )}
    >
      {withDot && <span className={cn('h-1.5 w-1.5 rounded-full', config.dot)} />}
      {config.label}
    </span>
  );
}
