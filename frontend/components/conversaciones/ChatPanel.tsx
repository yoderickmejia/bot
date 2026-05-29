'use client';

import { useEffect, useRef } from 'react';
import { format, parseISO } from 'date-fns';
import { es } from 'date-fns/locale';
import { Bot, Eye, MessageCircle, ShieldCheck } from 'lucide-react';

import { MessageBubble } from './MessageBubble';
import type { ConversacionResponse, EmpleadoResumen, SesionResumen } from '@/lib/api/types';
import { formatCountdown } from '@/lib/utils/format';

interface ChatPanelProps {
  empleado: EmpleadoResumen;
  sesion: SesionResumen | null;
  mensajes: ConversacionResponse[];
}

/**
 * Panel principal de chat: header con info de sesión, área scrolleable de
 * mensajes (auto-scroll al fondo si el usuario está cerca del fondo), footer
 * informativo (sin input — los admins solo auditan).
 */
export function ChatPanel({ empleado, sesion, mensajes }: ChatPanelProps) {
  const scrollRef = useRef<HTMLDivElement>(null);
  const isNearBottomRef = useRef(true);
  const lastCountRef = useRef(mensajes.length);

  // Auto-scroll cuando llegan nuevos mensajes (solo si estamos cerca del fondo)
  useEffect(() => {
    const grew = mensajes.length > lastCountRef.current;
    lastCountRef.current = mensajes.length;
    if (!grew) return;
    if (!isNearBottomRef.current) return;
    const el = scrollRef.current;
    if (!el) return;
    el.scrollTop = el.scrollHeight;
  }, [mensajes.length]);

  // Scroll inicial al fondo
  useEffect(() => {
    const el = scrollRef.current;
    if (el) el.scrollTop = el.scrollHeight;
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [empleado.cedula]);

  const handleScroll = (e: React.UIEvent<HTMLDivElement>) => {
    const { scrollTop, scrollHeight, clientHeight } = e.currentTarget;
    isNearBottomRef.current = scrollHeight - scrollTop - clientHeight < 120;
  };

  // Agrupar mensajes para insertar separadores de día
  const grouped = groupByDay(mensajes);

  return (
    <div className="flex flex-col overflow-hidden rounded-md border border-dwn-gray-3 bg-white shadow-card">
      {/* Header */}
      <div className="flex h-14 items-center gap-3 border-b border-dwn-gray-3 px-5">
        <div className="grid h-9 w-9 place-items-center rounded-full bg-dwn-green text-dwn-gold ring-2 ring-dwn-gold/20">
          <Bot className="h-4 w-4" />
        </div>
        <div className="min-w-0 leading-tight">
          <div className="flex items-center gap-2 text-[14px] font-semibold text-dwn-ink">
            RHRobot · WhatsApp Business
            {sesion && (
              <span className="inline-flex items-center gap-1.5 rounded bg-dwn-green-lt px-1.5 py-0.5 text-[11px] font-semibold text-dwn-green">
                <span className="h-1.5 w-1.5 rounded-full bg-dwn-green" />
                SESIÓN ACTIVA
              </span>
            )}
            {!sesion && (
              <span className="inline-flex items-center gap-1.5 rounded bg-dwn-gray-4 px-1.5 py-0.5 text-[11px] font-semibold text-dwn-gray-2">
                Sin sesión activa
              </span>
            )}
          </div>
          <div className="truncate text-[12px] text-dwn-gray-2">
            {sesion ? (
              <>
                Iniciada {format(parseISO(sesion.creada_en), "'el' d/MM 'a las' HH:mm", { locale: es })}{' '}
                · {mensajes.length} mensajes · expira en{' '}
                <span className="font-semibold text-dwn-ink-2 tabular-nums">
                  {formatCountdown(sesion.segundos_para_expirar)}
                </span>
              </>
            ) : (
              <>{mensajes.length} mensajes en el historial</>
            )}
          </div>
        </div>
      </div>

      {/* Mensajes */}
      <div
        ref={scrollRef}
        onScroll={handleScroll}
        className="chat-canvas scroll-area max-h-[720px] min-h-[420px] flex-1 space-y-4 overflow-y-auto px-4 py-5 sm:px-6"
        style={{
          backgroundColor: '#F5F7FA',
          backgroundImage:
            'radial-gradient(rgba(39,89,55,0.04) 1px, transparent 1px)',
          backgroundSize: '18px 18px',
        }}
      >
        {mensajes.length === 0 ? (
          <div className="grid h-full place-items-center text-center text-[13px] text-dwn-gray-2">
            <MessageCircle className="mb-2 h-8 w-8 opacity-40" />
            Esta conversación todavía no tiene mensajes.
          </div>
        ) : (
          grouped.map(({ date, items }) => (
            <div key={date} className="space-y-4">
              <DateDivider date={date} />
              {items.map((m) => (
                <MessageBubble
                  key={m.id}
                  message={m}
                  empleadoIniciales={empleado.iniciales}
                />
              ))}
            </div>
          ))
        )}
      </div>

      {/* Footer informativo */}
      <div className="flex items-center gap-3 border-t border-dwn-gray-3 bg-dwn-gray-4/60 px-5 py-3">
        <Eye className="h-4 w-4 text-dwn-gray-2" />
        <span className="text-[12.5px] text-dwn-gray-2">
          Vista de auditoría · solo lectura. Solo el bot responde al empleado.
        </span>
        <span className="ml-auto inline-flex items-center gap-1.5 text-[11.5px] text-dwn-gray-2">
          <ShieldCheck className="h-3.5 w-3.5 text-dwn-green" />
          Cifrado E2E (WhatsApp)
        </span>
      </div>
    </div>
  );
}

function DateDivider({ date }: { date: string }) {
  return (
    <div className="flex items-center gap-3">
      <div className="h-px flex-1 bg-dwn-gray-3" />
      <span className="rounded-full border border-dwn-gray-3 bg-white px-2 py-0.5 text-[11px] font-semibold uppercase tracking-wider text-dwn-gray-2">
        {date}
      </span>
      <div className="h-px flex-1 bg-dwn-gray-3" />
    </div>
  );
}

function groupByDay(
  mensajes: ConversacionResponse[],
): { date: string; items: ConversacionResponse[] }[] {
  const groups: { date: string; items: ConversacionResponse[] }[] = [];
  let currentKey = '';
  for (const m of mensajes) {
    const d = parseISO(m.timestamp);
    const key = format(d, 'yyyy-MM-dd');
    const label = isToday(d)
      ? `Hoy, ${format(d, "EEEE d 'de' MMMM", { locale: es })}`
      : format(d, "EEEE d 'de' MMMM 'de' yyyy", { locale: es });
    if (key !== currentKey) {
      groups.push({ date: label.charAt(0).toUpperCase() + label.slice(1), items: [] });
      currentKey = key;
    }
    groups[groups.length - 1]!.items.push(m);
  }
  return groups;
}

function isToday(d: Date): boolean {
  const t = new Date();
  return (
    d.getFullYear() === t.getFullYear() &&
    d.getMonth() === t.getMonth() &&
    d.getDate() === t.getDate()
  );
}
