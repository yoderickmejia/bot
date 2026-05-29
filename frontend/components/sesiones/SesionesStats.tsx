'use client';

import { Activity, Clock3, TimerOff, Users } from 'lucide-react';
import type { ComponentType } from 'react';

import type { SesionStats } from '@/lib/api/types';
import { cn } from '@/lib/utils';

export function SesionesStats({ stats }: { stats: SesionStats }) {
  return (
    <section className="grid grid-cols-2 gap-4 md:grid-cols-4">
      <Stat
        icon={Activity}
        label="Activas ahora"
        value={stats.activas_ahora}
      />
      <Stat
        icon={Clock3}
        label="Tiempo promedio"
        value={`${stats.tiempo_promedio_minutos} min`}
      />
      <Stat
        icon={TimerOff}
        label="Por expirar"
        value={stats.por_expirar}
        accent="danger"
      />
      <Stat icon={Users} label="Sesiones hoy" value={stats.sesiones_hoy} />
    </section>
  );
}

function Stat({
  icon: Icon,
  label,
  value,
  accent = 'default',
}: {
  icon: ComponentType<{ className?: string }>;
  label: string;
  value: number | string;
  accent?: 'default' | 'danger';
}) {
  return (
    <div className="rounded-md border border-dwn-gray-3 bg-white p-4 shadow-card">
      <div
        className={cn(
          'flex items-center gap-2 text-[11.5px] font-semibold uppercase tracking-wider',
          accent === 'danger' ? 'text-dwn-danger' : 'text-dwn-gray-2',
        )}
      >
        <Icon className="h-3.5 w-3.5" />
        {label}
      </div>
      <div
        className={cn(
          'mt-2 text-[24px] font-bold leading-none tabular-nums',
          accent === 'danger' ? 'text-dwn-danger' : 'text-dwn-ink',
        )}
      >
        {value}
      </div>
    </div>
  );
}
