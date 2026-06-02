'use client';

import { useCallback, useMemo, useState } from 'react';
import { useRouter, useSearchParams } from 'next/navigation';
import { AlertCircle, MessageSquareText, SearchX } from 'lucide-react';

import { CedulaSearch } from '@/components/conversaciones/CedulaSearch';
import { ChatPanel } from '@/components/conversaciones/ChatPanel';
import { EmpleadoSummary } from '@/components/conversaciones/EmpleadoSummary';
import {
  useConversacionLiveUpdates,
  useHistorial,
} from '@/lib/api/conversaciones';
import { buscarEmpleado } from '@/lib/api/empleados';
import { extractApiErrorMessage } from '@/lib/api/client';

export default function ConversacionesPage() {
  const router = useRouter();
  const params = useSearchParams();
  const cedula = params.get('cedula') ?? undefined;
  const [isResolving, setIsResolving] = useState(false);

  const handleSearch = useCallback(
    async (termino: string) => {
      // El término puede ser cédula O número de empleado. Lo resolvemos contra
      // Eikon para obtener la cédula canónica (los chats en Postgres se guardan
      // por cédula). Si no existe en Eikon, navegamos con el término crudo: puede
      // ser una cédula con conversaciones pero sin ficha (empleado dado de baja).
      setIsResolving(true);
      try {
        const empleado = await buscarEmpleado(termino);
        router.replace(
          `/conversaciones?cedula=${encodeURIComponent(empleado.cedula)}`,
          { scroll: false },
        );
      } catch {
        router.replace(`/conversaciones?cedula=${encodeURIComponent(termino)}`, {
          scroll: false,
        });
      } finally {
        setIsResolving(false);
      }
    },
    [router],
  );

  const { data, isLoading, isError, error } = useHistorial(cedula);

  // SSE solo cuando hay cedula activa
  useConversacionLiveUpdates(cedula);

  const foundState = useMemo<boolean | null>(() => {
    if (!cedula) return null;
    if (isLoading) return null;
    if (isError) return false;
    if (data?.empleado) return true;
    // Backend retorna 200 sin empleado si la cédula existe en conversaciones pero
    // no en SQL Server, o si hay mensajes pero no se pudo cargar empleado.
    return data ? (data.mensajes.length > 0 ? true : false) : null;
  }, [cedula, isLoading, isError, data]);

  return (
    <div className="space-y-6">
      {/* Title */}
      <div>
        <h1 className="text-[24px] font-bold tracking-tight text-dwn-ink">
          Conversaciones
        </h1>
        <p className="mt-1 text-[13.5px] text-dwn-gray-2">
          Audite el historial de conversaciones del bot RHRobot con los empleados.
        </p>
      </div>

      {/* Search */}
      <CedulaSearch
        initialValue={cedula ?? ''}
        found={foundState}
        isSearching={isResolving}
        onSearch={handleSearch}
      />

      {/* Estados */}
      {!cedula && <EmptyState />}

      {cedula && isError && (
        <ErrorPanel message={extractApiErrorMessage(error)} />
      )}

      {cedula && isLoading && <LoadingSkeleton />}

      {cedula && data &&
        (data.empleado || data.total_mensajes > 0 ? (
          <>
            {data.empleado ? (
              <EmpleadoSummary
                empleado={data.empleado}
                totalConversaciones={data.total_mensajes}
                totalSolicitudes={data.total_solicitudes}
              />
            ) : (
              <NoEmpleadoNotice cedula={cedula} />
            )}

            <ChatPanel
              empleado={
                data.empleado ?? {
                  cedula,
                  nombre_display: `Cédula ${cedula}`,
                  iniciales: '—',
                  cargo: null,
                  departamento: null,
                  sucursal: null,
                  telefono_whatsapp: null,
                  email: null,
                  fecha_ingreso: null,
                  numero_empleado: null,
                }
              }
              sesion={data.sesion_actual}
              mensajes={data.mensajes}
            />
          </>
        ) : (
          <NotFoundState termino={cedula} />
        ))}
    </div>
  );
}

function EmptyState() {
  return (
    <div className="grid place-items-center rounded-md border border-dashed border-dwn-gray-3 bg-white py-20 text-center shadow-card">
      <MessageSquareText className="mb-3 h-10 w-10 text-dwn-gray-2" />
      <h3 className="text-[16px] font-semibold text-dwn-ink">
        Ingresá una cédula para empezar
      </h3>
      <p className="mt-1 max-w-md text-[13px] text-dwn-gray-2">
        Buscá por número de cédula del empleado para ver su historial completo de
        conversación con el bot RHRobot.
      </p>
    </div>
  );
}

function NotFoundState({ termino }: { termino: string }) {
  return (
    <div className="grid place-items-center rounded-md border border-dashed border-dwn-gray-3 bg-white py-20 text-center shadow-card">
      <SearchX className="mb-3 h-10 w-10 text-dwn-gray-2" />
      <h3 className="text-[16px] font-semibold text-dwn-ink">Sin resultados</h3>
      <p className="mt-1 max-w-md text-[13px] text-dwn-gray-2">
        No se encontró ningún empleado con la cédula o número{' '}
        <span className="font-semibold tabular-nums">{termino}</span> en Eikon, ni
        conversaciones asociadas. Verificá el dato e intentá de nuevo.
      </p>
    </div>
  );
}

function NoEmpleadoNotice({ cedula }: { cedula: string }) {
  return (
    <div className="flex items-start gap-3 rounded-md border border-dwn-gold-lt bg-dwn-gold-lt/30 p-4">
      <AlertCircle className="mt-0.5 h-5 w-5 shrink-0 text-dwn-gold-dk" />
      <div className="text-[13.5px] text-dwn-ink-2">
        <div className="font-semibold">Empleado no encontrado en SQL Server</div>
        <div className="mt-0.5 text-[12.5px] text-dwn-gray-2">
          Hay conversaciones con la cédula{' '}
          <span className="font-semibold tabular-nums">{cedula}</span>, pero no se
          pudo cargar la ficha desde <code className="font-mono">qa_eikon_k8s.empleados</code>.
          Se muestra el historial igualmente.
        </div>
      </div>
    </div>
  );
}

function ErrorPanel({ message }: { message: string }) {
  return (
    <div className="grid place-items-center rounded-md border border-dwn-danger-lt bg-white p-10 shadow-card">
      <div className="max-w-md space-y-3 text-center">
        <div className="mx-auto grid h-10 w-10 place-items-center rounded-full bg-dwn-danger-lt text-dwn-danger">
          <AlertCircle className="h-5 w-5" />
        </div>
        <p className="text-[14px] text-dwn-ink-2">{message}</p>
      </div>
    </div>
  );
}

function LoadingSkeleton() {
  return (
    <div className="space-y-6">
      <div className="h-24 animate-pulse rounded-md border border-dwn-gray-3 bg-white" />
      <div className="h-[480px] animate-pulse rounded-md border border-dwn-gray-3 bg-white" />
    </div>
  );
}
