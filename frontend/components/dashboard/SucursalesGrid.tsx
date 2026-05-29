'use client';

import { Building2, Info } from 'lucide-react';

import type { SucursalCount } from '@/lib/api/types';

/**
 * Grilla de sucursales. Cada card muestra el conteo de empleados y una barra
 * de progreso relativa al máximo de la sucursal con más empleados.
 *
 * Si el campo `sucursal` no existe en la tabla empleados de SQL Server,
 * muestra un mensaje de feature no disponible.
 *
 * Replica /frontend/design/02-dashboard.html sección "Solicitudes por sucursal".
 */
export function SucursalesGrid({
  sucursales,
  disponible,
}: {
  sucursales: SucursalCount[];
  disponible: boolean;
}) {
  const max = Math.max(...sucursales.map((s) => s.total), 1);

  return (
    <section className="rounded-md border border-dwn-gray-3 bg-white p-6 shadow-card">
      <div className="mb-4 flex items-start justify-between">
        <div>
          <h2 className="text-[16px] font-semibold text-dwn-ink">
            Empleados por sucursal
          </h2>
          <p className="mt-0.5 text-[13px] text-dwn-gray-2">
            {disponible
              ? `Distribución actual en ${sucursales.length} ${sucursales.length === 1 ? 'sucursal' : 'sucursales'}`
              : 'No disponible — falta el campo `sucursal` en SQL Server'}
          </p>
        </div>
        <span className="text-[12.5px] text-dwn-gray-2">Origen: SQL Server</span>
      </div>

      {!disponible ? (
        <UnavailableNotice />
      ) : sucursales.length === 0 ? (
        <div className="grid h-32 place-items-center text-[13px] text-dwn-gray-2">
          Sin datos de sucursales todavía.
        </div>
      ) : (
        <div className="grid grid-cols-2 gap-3 md:grid-cols-3 lg:grid-cols-6">
          {sucursales.slice(0, 6).map((s, idx) => (
            <SucursalCard
              key={s.nombre}
              sucursal={s}
              max={max}
              isPrincipal={idx === 0}
            />
          ))}
        </div>
      )}
    </section>
  );
}

function SucursalCard({
  sucursal,
  max,
  isPrincipal,
}: {
  sucursal: SucursalCount;
  max: number;
  isPrincipal: boolean;
}) {
  const pct = (sucursal.total / max) * 100;
  return (
    <div className="rounded-md border border-dwn-gray-3 p-4">
      <div className="flex items-center justify-between">
        <Building2 className="h-4 w-4 text-dwn-green" aria-hidden />
        {isPrincipal && (
          <span className="rounded bg-dwn-green-lt px-1.5 py-px text-[10.5px] font-semibold uppercase tracking-wide text-dwn-green">
            Principal
          </span>
        )}
      </div>
      <div
        className="mt-3 truncate text-[12.5px] text-dwn-gray-2"
        title={sucursal.nombre}
      >
        {sucursal.nombre}
      </div>
      <div className="mt-1 text-[22px] font-bold leading-none tracking-tight text-dwn-ink">
        {sucursal.total.toLocaleString('es-DO')}
      </div>
      <div className="mt-3 h-1.5 overflow-hidden rounded-full bg-dwn-gray-3">
        <div
          className="h-full bg-dwn-green transition-all"
          style={{ width: `${pct}%` }}
        />
      </div>
    </div>
  );
}

function UnavailableNotice() {
  return (
    <div className="flex items-start gap-3 rounded-md border border-dwn-gold-lt bg-dwn-gold-lt/30 p-4">
      <Info className="mt-0.5 h-4 w-4 shrink-0 text-dwn-gold-dk" />
      <div className="text-[13px] text-dwn-ink-2">
        Esta sección requiere un campo <code className="rounded bg-white px-1 py-px font-mono text-[12px] text-dwn-ink">sucursal</code>{' '}
        en la tabla{' '}
        <code className="rounded bg-white px-1 py-px font-mono text-[12px] text-dwn-ink">
          qa_eikon_lab.empleados
        </code>
        . Cuando exista, el dashboard la consumirá automáticamente.
      </div>
    </div>
  );
}
