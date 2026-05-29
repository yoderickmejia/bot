'use client';

import { BadgeCheck } from 'lucide-react';

import type { EmpleadoResumen } from '@/lib/api/types';
import { formatPhoneDominican } from '@/lib/utils/format';

interface EmpleadoSummaryProps {
  empleado: EmpleadoResumen;
  totalConversaciones: number;
  totalSolicitudes: number;
}

/**
 * Card horizontal con datos clave del empleado + contadores.
 */
export function EmpleadoSummary({
  empleado,
  totalConversaciones,
  totalSolicitudes,
}: EmpleadoSummaryProps) {
  return (
    <section className="rounded-md border border-dwn-gray-3 bg-white p-5 shadow-card">
      <div className="flex flex-wrap items-center gap-5">
        <div
          className="grid h-14 w-14 shrink-0 place-items-center rounded-full bg-dwn-green text-[16px] font-bold text-white ring-4 ring-dwn-green-lt"
          aria-hidden
        >
          {empleado.iniciales}
        </div>

        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-center gap-3">
            <h2 className="text-[18px] font-bold tracking-tight text-dwn-ink">
              {empleado.nombre_display}
            </h2>
            <span className="inline-flex items-center gap-1 rounded bg-dwn-green-lt px-2 py-0.5 text-[11px] font-semibold uppercase tracking-wide text-dwn-green">
              <BadgeCheck className="h-3 w-3" /> Activo
            </span>
          </div>
          <dl className="mt-1 grid grid-cols-1 gap-x-6 gap-y-1 text-[12.5px] sm:grid-cols-2 md:grid-cols-4">
            <Item label="Cédula" value={empleado.cedula} tabular />
            <Item
              label="Teléfono"
              value={
                empleado.telefono_whatsapp
                  ? formatPhoneDominican(empleado.telefono_whatsapp)
                  : '—'
              }
              tabular
            />
            <Item label="Cargo" value={empleado.cargo ?? '—'} />
            <Item label="Sucursal" value={empleado.sucursal ?? '—'} />
          </dl>
        </div>

        <div className="flex shrink-0 items-center gap-3">
          <Stat label="Conversaciones" value={totalConversaciones} />
          <div className="h-10 w-px bg-dwn-gray-3" />
          <Stat label="Solicitudes" value={totalSolicitudes} />
        </div>
      </div>
    </section>
  );
}

function Item({
  label,
  value,
  tabular,
}: {
  label: string;
  value: string;
  tabular?: boolean;
}) {
  return (
    <div className="flex gap-1.5">
      <dt className="text-dwn-gray-2">{label}:</dt>
      <dd className={`font-semibold text-dwn-ink ${tabular ? 'tabular-nums' : ''}`}>
        {value}
      </dd>
    </div>
  );
}

function Stat({ label, value }: { label: string; value: number }) {
  return (
    <div className="text-right leading-tight">
      <div className="text-[11px] font-semibold uppercase tracking-wider text-dwn-gray-2">
        {label}
      </div>
      <div className="text-[20px] font-bold tabular-nums text-dwn-ink">{value}</div>
    </div>
  );
}
