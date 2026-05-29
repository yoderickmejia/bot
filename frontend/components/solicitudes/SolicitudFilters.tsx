'use client';

import { ChevronDown, Search, X } from 'lucide-react';

import { cn } from '@/lib/utils';

interface SolicitudFiltersProps {
  q: string;
  tipo: string | undefined;
  onChange: (changes: { q?: string; tipo?: string }) => void;
  onClear: () => void;
  hasActiveFilters: boolean;
}

// Tipos comunes pre-poblados (también acepta cualquier string libre via "Otro")
const TIPOS_COMUNES = [
  'Constancia de Trabajo',
  'Carta de Salario',
  'Recibo de Sueldo',
  'Certificación de Ingresos',
  'Constancia para Banco',
  'Volante de Pago',
  'vacaciones',
  'permiso',
  'certificado',
];

/**
 * Barra de filtros: búsqueda + tipo + botón limpiar.
 * La búsqueda hace match ILIKE en cédula o tipo en el backend.
 */
export function SolicitudFilters({
  q,
  tipo,
  onChange,
  onClear,
  hasActiveFilters,
}: SolicitudFiltersProps) {
  return (
    <div className="rounded-md border border-dwn-gray-3 bg-white p-4 shadow-card">
      <div className="flex flex-wrap items-end gap-3">
        {/* Búsqueda */}
        <div className="min-w-[220px] flex-1">
          <label
            htmlFor="solicitudes-search"
            className="mb-1.5 block text-[11.5px] font-semibold uppercase tracking-wide text-dwn-gray-2"
          >
            Búsqueda
          </label>
          <div
            className={cn(
              'flex h-10 items-center gap-2 rounded-md border bg-white px-3 transition-all',
              'focus-within:border-dwn-green focus-within:ring-4 focus-within:ring-dwn-green/10',
              'border-dwn-gray-3',
            )}
          >
            <Search className="h-4 w-4 text-dwn-gray-2" />
            <input
              id="solicitudes-search"
              type="search"
              placeholder="Cédula o tipo de solicitud"
              value={q}
              onChange={(e) => onChange({ q: e.target.value })}
              className="w-full text-[13.5px] placeholder:text-dwn-gray-2/80 focus:outline-none"
            />
            {q && (
              <button
                type="button"
                onClick={() => onChange({ q: '' })}
                className="rounded p-0.5 text-dwn-gray-2 hover:bg-dwn-gray-4"
                aria-label="Limpiar búsqueda"
              >
                <X className="h-3.5 w-3.5" />
              </button>
            )}
          </div>
        </div>

        {/* Tipo */}
        <div className="w-full sm:w-[240px]">
          <label
            htmlFor="solicitudes-tipo"
            className="mb-1.5 block text-[11.5px] font-semibold uppercase tracking-wide text-dwn-gray-2"
          >
            Tipo de solicitud
          </label>
          <div className="relative">
            <select
              id="solicitudes-tipo"
              value={tipo ?? ''}
              onChange={(e) => onChange({ tipo: e.target.value || undefined })}
              className="h-10 w-full appearance-none rounded-md border border-dwn-gray-3 bg-white px-3 pr-9 text-[13.5px] text-dwn-ink-2 focus:border-dwn-green focus:outline-none"
            >
              <option value="">Todos los tipos</option>
              {TIPOS_COMUNES.map((t) => (
                <option key={t} value={t}>
                  {t}
                </option>
              ))}
            </select>
            <ChevronDown className="pointer-events-none absolute right-3 top-3 h-4 w-4 text-dwn-gray-2" />
          </div>
        </div>

        {/* Limpiar */}
        {hasActiveFilters && (
          <button
            type="button"
            onClick={onClear}
            className="inline-flex h-10 items-center gap-1.5 rounded-md px-3 text-[13px] font-semibold text-dwn-gray-2 hover:text-dwn-ink-2"
          >
            <X className="h-3.5 w-3.5" />
            Limpiar filtros
          </button>
        )}
      </div>
    </div>
  );
}
