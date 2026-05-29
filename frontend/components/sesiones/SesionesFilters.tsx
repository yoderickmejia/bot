'use client';

import { ChevronDown, RefreshCw, Search } from 'lucide-react';

import { cn } from '@/lib/utils';

interface SesionesFiltersProps {
  q: string;
  filtro: 'todas' | 'autenticadas' | 'por_expirar';
  onChange: (changes: {
    q?: string;
    filtro?: 'todas' | 'autenticadas' | 'por_expirar';
  }) => void;
  isFetching: boolean;
  onRefresh: () => void;
}

export function SesionesFilters({
  q,
  filtro,
  onChange,
  isFetching,
  onRefresh,
}: SesionesFiltersProps) {
  return (
    <div className="rounded-md border border-dwn-gray-3 bg-white p-4 shadow-card">
      <div className="flex flex-wrap items-end gap-3">
        <div className="min-w-[260px] flex-1">
          <label
            htmlFor="sesiones-search"
            className="mb-1.5 block text-[11.5px] font-semibold uppercase tracking-wide text-dwn-gray-2"
          >
            Buscar sesión
          </label>
          <div className="flex h-10 items-center gap-2 rounded-md border border-dwn-gray-3 bg-white px-3 focus-within:border-dwn-green focus-within:ring-4 focus-within:ring-dwn-green/10">
            <Search className="h-4 w-4 text-dwn-gray-2" />
            <input
              id="sesiones-search"
              type="search"
              placeholder="Teléfono o cédula"
              value={q}
              onChange={(e) => onChange({ q: e.target.value })}
              className="w-full text-[13.5px] placeholder:text-dwn-gray-2/70 focus:outline-none"
            />
          </div>
        </div>

        <div className="w-full sm:w-[220px]">
          <label
            htmlFor="sesiones-filtro"
            className="mb-1.5 block text-[11.5px] font-semibold uppercase tracking-wide text-dwn-gray-2"
          >
            Filtro
          </label>
          <div className="relative">
            <select
              id="sesiones-filtro"
              value={filtro}
              onChange={(e) =>
                onChange({
                  filtro: e.target.value as 'todas' | 'autenticadas' | 'por_expirar',
                })
              }
              className="h-10 w-full appearance-none rounded-md border border-dwn-gray-3 bg-white px-3 pr-9 text-[13.5px] text-dwn-ink-2 focus:border-dwn-green focus:outline-none"
            >
              <option value="todas">Todas las sesiones</option>
              <option value="autenticadas">Solo autenticadas</option>
              <option value="por_expirar">Por expirar (&lt; 5 min)</option>
            </select>
            <ChevronDown className="pointer-events-none absolute right-3 top-3 h-4 w-4 text-dwn-gray-2" />
          </div>
        </div>

        <button
          type="button"
          onClick={onRefresh}
          disabled={isFetching}
          className="inline-flex h-10 items-center gap-2 rounded-md border border-dwn-gray-3 bg-white px-3.5 text-[13px] font-medium text-dwn-ink-2 hover:bg-dwn-gray-4 disabled:opacity-50"
        >
          <RefreshCw className={cn('h-4 w-4', isFetching && 'animate-spin')} />
          Actualizar
        </button>

        <div className="flex items-center gap-2 text-[12.5px] text-dwn-gray-2">
          <span className="relative flex h-1.5 w-1.5">
            <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-dwn-green opacity-70" />
            <span className="relative inline-flex h-1.5 w-1.5 rounded-full bg-dwn-green" />
          </span>
          SSE conectado
        </div>
      </div>
    </div>
  );
}
