'use client';

import { useState } from 'react';
import { Ban, Loader2 } from 'lucide-react';
import { toast } from 'sonner';

import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';
import { useRevokeSesionMutation } from '@/lib/api/sesiones';
import { extractApiErrorMessage } from '@/lib/api/client';
import type { SesionEnriched } from '@/lib/api/types';
import { formatPhoneDominican } from '@/lib/utils/format';

interface RevokeDialogProps {
  sesion: SesionEnriched | null;
  onClose: () => void;
}

export function RevokeDialog({ sesion, onClose }: RevokeDialogProps) {
  const mutation = useRevokeSesionMutation();
  const [error, setError] = useState<string | null>(null);

  const handleRevoke = async () => {
    if (!sesion) return;
    setError(null);
    try {
      await mutation.mutateAsync(sesion.telefono_whatsapp);
      toast.success('Sesión revocada correctamente');
      onClose();
    } catch (err) {
      const msg = extractApiErrorMessage(err);
      setError(msg);
    }
  };

  return (
    <Dialog
      open={sesion !== null}
      onOpenChange={(open) => {
        if (!open) {
          setError(null);
          onClose();
        }
      }}
    >
      <DialogContent>
        <DialogHeader>
          <div className="mb-2 grid h-10 w-10 place-items-center rounded-full bg-dwn-danger-lt text-dwn-danger">
            <Ban className="h-5 w-5" />
          </div>
          <DialogTitle>Revocar sesión activa</DialogTitle>
          <DialogDescription>
            La sesión del empleado se cerrará inmediatamente y deberá autenticarse de
            nuevo desde WhatsApp si quiere continuar.
          </DialogDescription>
        </DialogHeader>

        {sesion && (
          <div className="rounded-md border border-dwn-gray-3 bg-dwn-gray-4/60 p-4">
            <div className="flex items-center gap-3">
              <div className="grid h-10 w-10 shrink-0 place-items-center rounded-full bg-dwn-green text-[13px] font-semibold text-white">
                {sesion.empleado?.iniciales ?? '—'}
              </div>
              <div className="min-w-0 flex-1">
                <div className="truncate text-[14px] font-semibold text-dwn-ink">
                  {sesion.empleado?.nombre_display ?? 'Sin autenticar'}
                </div>
                <div className="truncate text-[12.5px] text-dwn-gray-2 tabular-nums">
                  {formatPhoneDominican(sesion.telefono_whatsapp)}
                  {sesion.cedula && ` · ${sesion.cedula}`}
                </div>
              </div>
            </div>
          </div>
        )}

        {error && (
          <div className="rounded-md border border-dwn-danger-lt bg-dwn-danger-lt/30 px-3 py-2 text-[13px] text-dwn-danger">
            {error}
          </div>
        )}

        <DialogFooter>
          <button
            type="button"
            onClick={onClose}
            className="inline-flex h-10 items-center justify-center rounded-md border border-dwn-gray-3 bg-white px-4 text-[13px] font-semibold text-dwn-ink-2 hover:bg-dwn-gray-4"
          >
            Cancelar
          </button>
          <button
            type="button"
            onClick={() => void handleRevoke()}
            disabled={mutation.isPending}
            className="inline-flex h-10 items-center justify-center gap-2 rounded-md bg-dwn-danger px-4 text-[13px] font-semibold text-white hover:brightness-110 disabled:opacity-50"
          >
            {mutation.isPending ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : (
              <Ban className="h-4 w-4" />
            )}
            Revocar sesión
          </button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
