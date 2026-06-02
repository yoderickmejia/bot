'use client';

import { format, parseISO } from 'date-fns';
import { es } from 'date-fns/locale';
import { BadgeCheck, IdCard, UserSquare2 } from 'lucide-react';

import type { EmpleadoResumen } from '@/lib/api/types';

interface EmpleadoCardProps {
  empleado: EmpleadoResumen | null;
  solicitudesAnteriores: number;
}

/**
 * Card con datos del empleado en el detalle de solicitud.
 * Si el empleado no se pudo cargar desde SQL Server, muestra solo la cédula
 * con un aviso.
 */
export function EmpleadoCard({ empleado, solicitudesAnteriores }: EmpleadoCardProps) {
  if (empleado === null) {
    return (
      <Section title="Datos del empleado">
        <div className="p-6 text-[13px] text-dwn-gray-2">
          No se pudieron cargar los datos del empleado desde SQL Server. Es posible
          que la cédula no exista en <code className="font-mono">qa_eikon_k8s.empleados</code>.
        </div>
      </Section>
    );
  }

  return (
    <Section title="Datos del empleado">
      <div className="p-6">
        {/* Header: avatar + nombre + cargo + badges */}
        <div className="flex items-start gap-5">
          <div className="grid h-16 w-16 shrink-0 place-items-center rounded-full bg-dwn-green text-[20px] font-bold text-white ring-4 ring-dwn-green-lt">
            {empleado.iniciales}
          </div>
          <div className="min-w-0 flex-1">
            <div className="text-[18px] font-bold tracking-tight text-dwn-ink">
              {empleado.nombre_display}
            </div>
            {empleado.cargo && (
              <div className="mt-0.5 text-[13px] text-dwn-gray-2">{empleado.cargo}</div>
            )}
            <div className="mt-2 flex flex-wrap items-center gap-2">
              <span className="inline-flex items-center gap-1 rounded bg-dwn-green-lt px-1.5 py-0.5 text-[11px] font-semibold uppercase tracking-wide text-dwn-green">
                <BadgeCheck className="h-3 w-3" />
                Activo
              </span>
              {empleado.numero_empleado && (
                <span className="inline-flex items-center gap-1 rounded bg-dwn-gray-4 px-1.5 py-0.5 text-[11px] font-semibold uppercase tracking-wide text-dwn-gray-2">
                  <IdCard className="h-3 w-3" />
                  {empleado.numero_empleado}
                </span>
              )}
            </div>
          </div>
        </div>

        {/* Grid de datos */}
        <div className="mt-6 grid grid-cols-2 gap-x-6 gap-y-5 md:grid-cols-3">
          <Field label="Cédula" value={<span className="tabular-nums">{empleado.cedula}</span>} />
          <Field
            label="Teléfono"
            value={
              empleado.telefono_whatsapp ? (
                <span className="flex items-center gap-1.5 tabular-nums">
                  {empleado.telefono_whatsapp}
                  <BadgeCheck className="h-3.5 w-3.5 text-dwn-green" />
                </span>
              ) : null
            }
          />
          <Field label="Email" value={empleado.email} />
          <Field label="Cargo" value={empleado.cargo} />
          <Field label="Departamento" value={empleado.departamento} />
          <Field label="Sucursal" value={empleado.sucursal} />
          <Field
            label="Fecha de ingreso"
            value={
              empleado.fecha_ingreso
                ? format(parseISO(empleado.fecha_ingreso), "d 'de' MMMM 'de' yyyy", {
                    locale: es,
                  })
                : null
            }
          />
          <Field
            label="Solicitudes anteriores"
            value={
              <>
                <span className="tabular-nums">{solicitudesAnteriores}</span>
                {solicitudesAnteriores > 0 && (
                  <span className="ml-1 text-dwn-gray-2 font-normal">emitidas</span>
                )}
              </>
            }
          />
        </div>
      </div>
    </Section>
  );
}

function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <div className="rounded-md border border-dwn-gray-3 bg-white shadow-card">
      <div className="flex items-center justify-between border-b border-dwn-gray-3 px-6 py-4">
        <div className="flex items-center gap-2.5">
          <div className="grid h-7 w-7 place-items-center rounded-md bg-dwn-green-lt text-dwn-green">
            <UserSquare2 className="h-4 w-4" />
          </div>
          <h2 className="text-[15px] font-semibold text-dwn-ink">{title}</h2>
        </div>
      </div>
      {children}
    </div>
  );
}

function Field({ label, value }: { label: string; value: React.ReactNode | null }) {
  return (
    <div>
      <div className="mb-1 text-[11px] font-semibold uppercase tracking-wider text-dwn-gray-2">
        {label}
      </div>
      <div className="text-[14px] font-semibold text-dwn-ink">{value ?? '—'}</div>
    </div>
  );
}
