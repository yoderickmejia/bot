'use client';

import Link from 'next/link';
import { format } from 'date-fns';
import { es } from 'date-fns/locale';
import { Eye, FileText } from 'lucide-react';

import { StatusBadge } from './StatusBadge';
import type { SolicitudConEmpleado } from '@/lib/api/types';
import { shortRef } from '@/lib/utils/format';
import { cn } from '@/lib/utils';

interface SolicitudesTableProps {
  items: SolicitudConEmpleado[];
  isLoading?: boolean;
}

/**
 * Tabla del listado de solicitudes.
 * Responsive: oculta columnas menos prioritarias en pantallas pequeñas.
 */
export function SolicitudesTable({ items, isLoading }: SolicitudesTableProps) {
  if (isLoading && items.length === 0) {
    return <TableSkeleton />;
  }

  if (items.length === 0) {
    return (
      <div className="grid place-items-center rounded-md border border-dwn-gray-3 bg-white py-16 text-center shadow-card">
        <FileText className="mb-3 h-8 w-8 text-dwn-gray-2" />
        <h3 className="text-[15px] font-semibold text-dwn-ink">
          No hay solicitudes para mostrar
        </h3>
        <p className="mt-1 text-[13px] text-dwn-gray-2">
          Probá ajustar los filtros o esperá a que lleguen nuevas solicitudes por WhatsApp.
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
              <Th>ID</Th>
              <Th className="hidden md:table-cell">Fecha</Th>
              <Th className="hidden lg:table-cell">Cédula</Th>
              <Th>Empleado</Th>
              <Th className="hidden sm:table-cell">Caso</Th>
              <Th className="hidden md:table-cell">Tipo</Th>
              <Th className="hidden xl:table-cell">Sucursal</Th>
              <Th>Estado</Th>
              <Th className="text-right pr-5">Acciones</Th>
            </tr>
          </thead>
          <tbody className="divide-y divide-dwn-gray-3 text-dwn-ink-2">
            {items.map((sol) => (
              <Row key={sol.id} sol={sol} />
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
  children: React.ReactNode;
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

function Row({ sol }: { sol: SolicitudConEmpleado }) {
  const fecha = new Date(sol.creada_en);
  const empleado = sol.empleado;

  return (
    <tr className="transition-colors hover:bg-dwn-green-lt/50">
      <td className="px-3 py-3 font-semibold tabular-nums text-dwn-ink">
        <Link href={`/solicitudes/${sol.id}`} className="hover:underline">
          #{shortRef('SOL', sol.id)}
        </Link>
      </td>
      <td className="hidden px-3 py-3 tabular-nums text-dwn-gray-2 md:table-cell">
        {format(fecha, 'dd/MM/yy · HH:mm', { locale: es })}
      </td>
      <td className="hidden px-3 py-3 tabular-nums lg:table-cell">{sol.cedula}</td>
      <td className="px-3 py-3">
        <div className="flex items-center gap-2.5">
          <div
            className="grid h-7 w-7 shrink-0 place-items-center rounded-full bg-dwn-green text-[10.5px] font-semibold text-white"
            aria-hidden
          >
            {empleado?.iniciales ?? '—'}
          </div>
          <div className="min-w-0 leading-tight">
            <div className="truncate font-semibold text-dwn-ink">
              {empleado?.nombre_display ?? `Cédula ${sol.cedula}`}
            </div>
            <div className="truncate text-[11.5px] text-dwn-gray-2">
              {empleado?.cargo ?? '—'}
            </div>
          </div>
        </div>
      </td>
      <td className="hidden px-3 py-3 sm:table-cell">
        {sol.numero_caso ? (
          <span className="font-mono text-[12px] font-medium text-dwn-ink">
            {sol.numero_caso}
          </span>
        ) : (
          <span className="text-dwn-gray-2">—</span>
        )}
      </td>
      <td className="hidden px-3 py-3 md:table-cell">{sol.tipo}</td>
      <td className="hidden px-3 py-3 text-dwn-gray-2 xl:table-cell">
        {empleado?.sucursal ?? '—'}
      </td>
      <td className="px-3 py-3">
        <StatusBadge estado={sol.estado} />
      </td>
      <td className="px-3 py-3 pr-5 text-right">
        <Link
          href={`/solicitudes/${sol.id}`}
          className="inline-flex h-8 items-center gap-1.5 whitespace-nowrap rounded-md border border-dwn-green px-3 text-[12px] font-semibold text-dwn-green hover:bg-dwn-green hover:text-white"
        >
          <Eye className="h-3.5 w-3.5" /> Ver detalle
        </Link>
      </td>
    </tr>
  );
}

function TableSkeleton() {
  return (
    <div className="overflow-hidden rounded-md border border-dwn-gray-3 bg-white shadow-card">
      <div className="space-y-2 p-4">
        {Array.from({ length: 6 }).map((_, i) => (
          <div key={i} className="flex items-center gap-3">
            <div className="h-7 w-7 animate-pulse rounded-full bg-dwn-gray-3" />
            <div className="flex-1 space-y-2">
              <div className="h-4 w-1/3 animate-pulse rounded bg-dwn-gray-3" />
              <div className="h-3 w-1/4 animate-pulse rounded bg-dwn-gray-3" />
            </div>
            <div className="h-6 w-20 animate-pulse rounded bg-dwn-gray-3" />
            <div className="h-8 w-24 animate-pulse rounded bg-dwn-gray-3" />
          </div>
        ))}
      </div>
    </div>
  );
}
