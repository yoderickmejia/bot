'use client';

import { Sheet, SheetContent, SheetDescription, SheetTitle } from '@/components/ui/sheet';
import { Sidebar } from './Sidebar';

interface MobileNavProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
}

/**
 * Drawer mobile que contiene el mismo Sidebar usado en desktop.
 * Se abre desde el botón hamburger del Header y se cierra al navegar
 * (vía callback onNavigate) o al click fuera / ESC (manejado por Radix).
 */
export function MobileNav({ open, onOpenChange }: MobileNavProps) {
  return (
    <Sheet open={open} onOpenChange={onOpenChange}>
      <SheetContent
        side="left"
        className="w-[244px] max-w-[244px] border-0 bg-dwn-green p-0"
      >
        {/* Requeridos por Radix Dialog para accesibilidad; ocultos visualmente */}
        <SheetTitle className="sr-only">Menú de navegación</SheetTitle>
        <SheetDescription className="sr-only">
          Navegación principal del portal admin
        </SheetDescription>
        <Sidebar onNavigate={() => onOpenChange(false)} />
      </SheetContent>
    </Sheet>
  );
}
