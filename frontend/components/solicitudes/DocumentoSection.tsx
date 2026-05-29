'use client';

import { useRef, useState } from 'react';
import {
  AlertTriangle,
  CheckCircle2,
  CloudUpload,
  Download,
  FileText,
  Loader2,
  MessageCircle,
  RotateCcw,
  Send,
  Trash2,
} from 'lucide-react';
import { toast } from 'sonner';

import {
  useDeletePdfMutation,
  useSendPdfMutation,
  useUploadPdfMutation,
} from '@/lib/api/solicitudes';
import { extractApiErrorMessage } from '@/lib/api/client';
import { useAuth } from '@/lib/auth/AuthContext';
import type { SolicitudDetail } from '@/lib/api/types';
import { cn } from '@/lib/utils';

const MAX_SIZE_MB = 10;

interface DocumentoSectionProps {
  solicitud: SolicitudDetail;
}

export function DocumentoSection({ solicitud }: DocumentoSectionProps) {
  const { isAdmin } = useAuth();
  const fileInputRef = useRef<HTMLInputElement>(null);
  const [isDragging, setIsDragging] = useState(false);

  const uploadMutation = useUploadPdfMutation(solicitud.id);
  const deleteMutation = useDeletePdfMutation(solicitud.id);
  const sendMutation = useSendPdfMutation(solicitud.id);

  const telefono = solicitud.empleado?.telefono_whatsapp;

  const handleFile = async (file: File | undefined) => {
    if (!file) return;
    if (file.type !== 'application/pdf') {
      toast.error('Solo se aceptan archivos PDF');
      return;
    }
    if (file.size > MAX_SIZE_MB * 1024 * 1024) {
      toast.error(`El archivo excede el límite de ${MAX_SIZE_MB} MB`);
      return;
    }
    try {
      await uploadMutation.mutateAsync(file);
      toast.success('PDF subido correctamente');
    } catch (err) {
      toast.error(extractApiErrorMessage(err));
    }
  };

  const handleDelete = async () => {
    if (!confirm('¿Eliminar el PDF adjunto? Esta acción no se puede deshacer.')) return;
    try {
      await deleteMutation.mutateAsync();
      toast.success('PDF eliminado');
    } catch (err) {
      toast.error(extractApiErrorMessage(err));
    }
  };

  const handleSend = async () => {
    if (
      !confirm(
        `¿Enviar el PDF al empleado por WhatsApp (${telefono ?? 'número desconocido'})? La solicitud quedará marcada como completada.`,
      )
    )
      return;
    try {
      await sendMutation.mutateAsync();
      toast.success('PDF enviado al empleado por WhatsApp');
    } catch (err) {
      toast.error(extractApiErrorMessage(err));
    }
  };

  const onDragOver: React.DragEventHandler = (e) => {
    e.preventDefault();
    if (isAdmin) setIsDragging(true);
  };
  const onDragLeave: React.DragEventHandler = () => setIsDragging(false);
  const onDrop: React.DragEventHandler = (e) => {
    e.preventDefault();
    setIsDragging(false);
    if (!isAdmin) return;
    const file = e.dataTransfer.files[0];
    void handleFile(file);
  };

  return (
    <div className="rounded-md border border-dwn-gray-3 bg-white shadow-card">
      <div className="flex items-center justify-between border-b border-dwn-gray-3 px-6 py-4">
        <div className="flex items-center gap-2.5">
          <div className="grid h-7 w-7 place-items-center rounded-md bg-dwn-green-lt text-dwn-green">
            <FileText className="h-4 w-4" />
          </div>
          <h2 className="text-[15px] font-semibold text-dwn-ink">Documento a emitir</h2>
        </div>
        {solicitud.tiene_pdf ? (
          <span className="inline-flex items-center gap-1.5 rounded bg-dwn-green-lt px-2 py-0.5 text-[11.5px] font-semibold text-dwn-green">
            <CheckCircle2 className="h-3 w-3" /> PDF cargado
          </span>
        ) : (
          <span className="inline-flex items-center gap-1.5 rounded bg-dwn-gold-lt px-2 py-0.5 text-[11.5px] font-semibold text-dwn-gold-dk">
            <AlertTriangle className="h-3 w-3" /> Falta PDF
          </span>
        )}
      </div>

      {/* Hidden input — usado tanto por dropzone como por botones */}
      <input
        ref={fileInputRef}
        type="file"
        accept="application/pdf"
        className="hidden"
        onChange={(e) => void handleFile(e.target.files?.[0])}
      />

      <div className="p-6">
        {solicitud.tiene_pdf ? (
          <PdfPreviewSection
            solicitudId={solicitud.id}
            isAdmin={isAdmin}
            isUploading={uploadMutation.isPending}
            isDeleting={deleteMutation.isPending}
            isSending={sendMutation.isPending}
            telefono={telefono}
            onReplace={() => fileInputRef.current?.click()}
            onDelete={handleDelete}
            onSend={handleSend}
          />
        ) : (
          <Dropzone
            isAdmin={isAdmin}
            isDragging={isDragging}
            isUploading={uploadMutation.isPending}
            onDragOver={onDragOver}
            onDragLeave={onDragLeave}
            onDrop={onDrop}
            onSelectClick={() => fileInputRef.current?.click()}
          />
        )}
      </div>
    </div>
  );
}

// ─── PDF presente: preview + acciones ────────────────────────────────────────

function PdfPreviewSection({
  solicitudId,
  isAdmin,
  isUploading,
  isDeleting,
  isSending,
  telefono,
  onReplace,
  onDelete,
  onSend,
}: {
  solicitudId: string;
  isAdmin: boolean;
  isUploading: boolean;
  isDeleting: boolean;
  isSending: boolean;
  telefono: string | null | undefined;
  onReplace: () => void;
  onDelete: () => void;
  onSend: () => void;
}) {
  const pdfUrl = `/api/v1/admin/solicitudes/${solicitudId}/pdf`;

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 gap-6 md:grid-cols-[280px_1fr]">
        {/* Preview iframe */}
        <div className="rounded-md border border-dwn-gray-3 bg-dwn-gray-4 p-2">
          <iframe
            src={pdfUrl}
            className="h-[340px] w-full rounded-sm bg-white"
            title="Vista previa del PDF"
          />
          <a
            href={pdfUrl}
            target="_blank"
            rel="noreferrer"
            className="mt-2 inline-flex w-full items-center justify-center gap-1.5 rounded text-[12px] font-medium text-dwn-green hover:text-dwn-green-dk"
          >
            <Download className="h-3.5 w-3.5" />
            Descargar / abrir
          </a>
        </div>

        {/* Acciones + destinatario + CTA */}
        <div className="space-y-5">
          {isAdmin && (
            <div className="flex flex-wrap items-center gap-2">
              <button
                type="button"
                onClick={onReplace}
                disabled={isUploading}
                className="inline-flex h-9 items-center gap-1.5 rounded-md border border-dwn-gray-3 bg-white px-3 text-[12.5px] font-medium text-dwn-ink-2 hover:bg-dwn-gray-4 disabled:opacity-50"
              >
                {isUploading ? (
                  <Loader2 className="h-3.5 w-3.5 animate-spin" />
                ) : (
                  <RotateCcw className="h-3.5 w-3.5" />
                )}
                Reemplazar
              </button>
              <button
                type="button"
                onClick={onDelete}
                disabled={isDeleting}
                className="inline-flex h-9 items-center gap-1.5 rounded-md px-3 text-[12.5px] font-medium text-dwn-danger hover:bg-dwn-danger-lt disabled:opacity-50"
              >
                {isDeleting ? (
                  <Loader2 className="h-3.5 w-3.5 animate-spin" />
                ) : (
                  <Trash2 className="h-3.5 w-3.5" />
                )}
                Eliminar
              </button>
            </div>
          )}

          {/* Destinatario */}
          <div className="rounded-md border border-dwn-gray-3 bg-dwn-gray-4/60 p-4">
            <div className="flex items-start gap-3">
              <div className="grid h-8 w-8 place-items-center rounded-md bg-[#25D366]/10 text-[#25D366]">
                <MessageCircle className="h-4 w-4" />
              </div>
              <div className="min-w-0 flex-1">
                <div className="text-[11.5px] font-semibold uppercase tracking-wider text-dwn-gray-2">
                  Se enviará por WhatsApp a
                </div>
                {telefono ? (
                  <div className="mt-0.5 text-[15px] font-semibold tabular-nums text-dwn-ink">
                    {telefono}
                  </div>
                ) : (
                  <div className="mt-0.5 text-[13px] font-medium text-dwn-danger">
                    Sin número registrado — el empleado debe escribir primero por WhatsApp
                  </div>
                )}
              </div>
            </div>
          </div>

          {/* CTA enviar */}
          {isAdmin && (
            <>
              <button
                type="button"
                onClick={onSend}
                disabled={isSending || !telefono}
                className="group inline-flex h-12 w-full items-center justify-center gap-2.5 rounded-md bg-dwn-gold text-[15px] font-bold text-dwn-green-dk shadow-card transition-colors hover:bg-dwn-gold-dk disabled:cursor-not-allowed disabled:opacity-50"
              >
                {isSending ? (
                  <>
                    <Loader2 className="h-5 w-5 animate-spin" />
                    Enviando…
                  </>
                ) : (
                  <>
                    <Send className="h-5 w-5" />
                    Enviar PDF por WhatsApp
                  </>
                )}
              </button>
              <p className="text-[12px] text-dwn-gray-2">
                Al enviar, la solicitud pasará automáticamente a{' '}
                <span className="font-semibold text-dwn-ink-2">&quot;Completada&quot;</span>{' '}
                y se notificará al empleado.
              </p>
            </>
          )}
        </div>
      </div>
    </div>
  );
}

// ─── PDF ausente: dropzone ───────────────────────────────────────────────────

function Dropzone({
  isAdmin,
  isDragging,
  isUploading,
  onDragOver,
  onDragLeave,
  onDrop,
  onSelectClick,
}: {
  isAdmin: boolean;
  isDragging: boolean;
  isUploading: boolean;
  onDragOver: React.DragEventHandler;
  onDragLeave: React.DragEventHandler;
  onDrop: React.DragEventHandler;
  onSelectClick: () => void;
}) {
  if (!isAdmin) {
    return (
      <div className="grid place-items-center rounded-md border-2 border-dashed border-dwn-gray-3 bg-dwn-gray-4/40 p-10 text-center">
        <FileText className="mb-2 h-8 w-8 text-dwn-gray-2" />
        <p className="text-[13.5px] font-medium text-dwn-ink-2">
          Esta solicitud aún no tiene PDF adjunto
        </p>
        <p className="text-[12.5px] text-dwn-gray-2">
          Un administrador puede adjuntarlo desde este panel.
        </p>
      </div>
    );
  }

  return (
    <div
      onDragOver={onDragOver}
      onDragLeave={onDragLeave}
      onDrop={onDrop}
      className={cn(
        'flex items-center gap-4 rounded-md border-2 border-dashed bg-dwn-green-lt/40 p-6 transition-colors',
        isDragging
          ? 'border-dwn-green bg-dwn-green-lt'
          : 'border-dwn-green/30 hover:border-dwn-green/50',
      )}
    >
      <div className="grid h-10 w-10 shrink-0 place-items-center rounded-md border border-dwn-green/30 bg-white text-dwn-green">
        {isUploading ? (
          <Loader2 className="h-5 w-5 animate-spin" />
        ) : (
          <CloudUpload className="h-5 w-5" />
        )}
      </div>
      <div className="min-w-0 flex-1">
        <div className="text-[13.5px] font-semibold text-dwn-ink-2">
          {isUploading ? 'Subiendo PDF…' : 'Cargar documento PDF'}
        </div>
        <div className="text-[12.5px] text-dwn-gray-2">
          Arrastrá el PDF acá o{' '}
          <button
            type="button"
            onClick={onSelectClick}
            disabled={isUploading}
            className="font-semibold text-dwn-green underline underline-offset-2 hover:text-dwn-green-dk disabled:opacity-50"
          >
            seleccionalo de tu equipo
          </button>{' '}
          · Máx. {MAX_SIZE_MB} MB
        </div>
      </div>
    </div>
  );
}
