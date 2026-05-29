'use client';

import { ChevronDown, Loader2 } from 'lucide-react';
import { toast } from 'sonner';

import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu';
import { useUpdateEstadoMutation } from '@/lib/api/solicitudes';
import { extractApiErrorMessage } from '@/lib/api/client';
import { useAuth } from '@/lib/auth/AuthContext';
import type { EstadoSolicitud } from '@/lib/api/types';

import { StatusBadge } from './StatusBadge';

interface EstadoControlProps {
  solicitudId: string;
  estado: EstadoSolicitud;
}

const ESTADOS: { value: EstadoSolicitud; label: string }[] = [
  { value: 'pendiente', label: 'Pendiente' },
  { value: 'en_proceso', label: 'En proceso' },
  { value: 'completada', label: 'Completada' },
  { value: 'rechazada', label: 'Rechazada' },
];

/**
 * Control para cambiar el estado de una solicitud.
 * Muestra el estado actual como badge y un dropdown para cambiarlo.
 * Si el usuario es viewer, solo muestra el badge sin el dropdown.
 */
export function EstadoControl({ solicitudId, estado }: EstadoControlProps) {
  const { isAdmin } = useAuth();
  const mutation = useUpdateEstadoMutation(solicitudId);

  const handleChange = async (nuevo: EstadoSolicitud) => {
    if (nuevo === estado) return;
    try {
      await mutation.mutateAsync(nuevo);
      toast.success(
        `Estado actualizado a ${ESTADOS.find((e) => e.value === nuevo)?.label ?? nuevo}`,
      );
    } catch (err) {
      toast.error(extractApiErrorMessage(err));
    }
  };

  if (!isAdmin) {
    return <StatusBadge estado={estado} size="md" />;
  }

  return (
    <DropdownMenu>
      <div className="inline-flex h-11 items-center overflow-hidden rounded-md border border-dwn-gray-3 bg-white">
        <div className="h-full px-3">
          <div className="flex h-full items-center">
            <StatusBadge estado={estado} size="md" />
          </div>
        </div>
        <DropdownMenuTrigger asChild>
          <button
            type="button"
            disabled={mutation.isPending}
            className="inline-flex h-full items-center gap-1.5 border-l border-dwn-gray-3 px-3 text-[12.5px] font-semibold text-dwn-ink-2 hover:bg-dwn-gray-4 disabled:opacity-50"
          >
            {mutation.isPending ? (
              <Loader2 className="h-3.5 w-3.5 animate-spin" />
            ) : (
              <>
                Cambiar estado
                <ChevronDown className="h-3.5 w-3.5" />
              </>
            )}
          </button>
        </DropdownMenuTrigger>
      </div>
      <DropdownMenuContent align="end">
        <DropdownMenuLabel>Cambiar estado</DropdownMenuLabel>
        <DropdownMenuSeparator />
        {ESTADOS.map((e) => (
          <DropdownMenuItem
            key={e.value}
            onSelect={() => void handleChange(e.value)}
            disabled={e.value === estado}
          >
            <StatusBadge estado={e.value} />
            <span className="ml-1">{e.label}</span>
            {e.value === estado && (
              <span className="ml-auto text-[11px] text-dwn-gray-2">actual</span>
            )}
          </DropdownMenuItem>
        ))}
      </DropdownMenuContent>
    </DropdownMenu>
  );
}
