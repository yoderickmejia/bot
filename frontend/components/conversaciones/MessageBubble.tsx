'use client';

import { format, parseISO } from 'date-fns';
import { es } from 'date-fns/locale';
import {
  AlertCircle,
  Banknote,
  Bot,
  CalendarDays,
  CheckCheck,
  Database,
  HelpCircle,
  ListChecks,
  MessageSquare,
  Phone,
  Send,
} from 'lucide-react';
import type { ComponentType } from 'react';

import type { ConversacionResponse } from '@/lib/api/types';
import { cn } from '@/lib/utils';

interface MessageBubbleProps {
  message: ConversacionResponse;
  empleadoIniciales: string;
}

/**
 * Burbuja de chat estilo WhatsApp.
 * - User: izquierda, bg blanco, avatar con iniciales del empleado.
 * - Bot:  derecha,  bg verde-lt, avatar Bot icon sobre dwn-green.
 * Si el mensaje del bot tiene `accion_ollama` en metadata, se muestra
 * como tag debajo del bubble.
 */
export function MessageBubble({ message, empleadoIniciales }: MessageBubbleProps) {
  const isBot = message.rol === 'bot';
  const time = format(parseISO(message.timestamp), 'hh:mm a', { locale: es });
  const accion = (message.metadata_extra?.accion_ollama as string | undefined) ?? null;
  const evento = (message.metadata_extra?.evento as string | undefined) ?? null;

  return (
    <div className={cn('flex items-end gap-2', isBot && 'justify-end')}>
      {!isBot && <UserAvatar iniciales={empleadoIniciales} />}
      <div className="max-w-[80%] sm:max-w-[65%]">
        <div
          className={cn(
            'rounded-md px-3.5 py-2.5',
            isBot
              ? 'rounded-br-sm border border-dwn-green bg-dwn-green-lt'
              : 'rounded-bl-sm border border-dwn-gray-3 bg-white shadow-card',
          )}
        >
          {isBot && (
            <div className="mb-1 flex items-center gap-1.5">
              <Bot className="h-3 w-3 text-dwn-green" />
              <span className="text-[10.5px] font-bold uppercase tracking-wide text-dwn-green">
                RHRobot
              </span>
            </div>
          )}
          <p className="whitespace-pre-wrap text-[14px] leading-relaxed text-dwn-ink-2">
            {message.contenido}
          </p>
        </div>
        <div
          className={cn(
            'mt-1 flex items-center gap-2 px-1 text-[10.5px] text-dwn-gray-2 tabular-nums',
            isBot && 'justify-end',
          )}
        >
          {accion && <ActionTag accion={accion} />}
          {evento === 'autenticacion_exitosa' && (
            <span className="inline-flex items-center gap-1 rounded border border-dwn-green/20 bg-white px-1.5 py-0.5 font-semibold text-dwn-green">
              <CheckCheck className="h-2.5 w-2.5" /> autenticación exitosa
            </span>
          )}
          <span>{time}</span>
          {isBot && <CheckCheck className="h-3.5 w-3.5 text-dwn-info" />}
        </div>
      </div>
      {isBot && <BotAvatar />}
    </div>
  );
}

function UserAvatar({ iniciales }: { iniciales: string }) {
  return (
    <div
      className="grid h-7 w-7 shrink-0 place-items-center rounded-full bg-dwn-green text-[10px] font-semibold text-white"
      aria-hidden
    >
      {iniciales}
    </div>
  );
}

function BotAvatar() {
  return (
    <div
      className="grid h-7 w-7 shrink-0 place-items-center rounded-full bg-dwn-green text-dwn-gold"
      aria-hidden
    >
      <Bot className="h-3.5 w-3.5" />
    </div>
  );
}

const ACCION_ICONS: Record<string, ComponentType<{ className?: string }>> = {
  responder: MessageSquare,
  consultar_dato: Database,
  calcular_vacaciones: CalendarDays,
  calcular_fecha_pago: Banknote,
  crear_reclamo: AlertCircle,
  agendar_llamada: Phone,
  consultar_solicitudes: ListChecks,
  pedir_datos: Send,
  ayuda: HelpCircle,
};

function ActionTag({ accion }: { accion: string }) {
  const Icon = ACCION_ICONS[accion] ?? MessageSquare;
  return (
    <span className="inline-flex items-center gap-1 rounded border border-dwn-green/20 bg-white px-1.5 py-0.5 font-semibold text-dwn-green">
      <Icon className="h-2.5 w-2.5" />
      {accion}
    </span>
  );
}
