'use client';

import { useEffect, useState } from 'react';
import { CheckCircle2, IdCard, Loader2, Search, X } from 'lucide-react';

import { cn } from '@/lib/utils';

interface CedulaSearchProps {
  initialValue?: string;
  found: boolean | null; // null = no buscada todavía
  isSearching?: boolean; // resolviendo el empleado en Eikon
  onSearch: (termino: string) => void;
}

/**
 * Input para buscar un empleado por cédula O número de empleado. Quita espacios
 * y dispara la búsqueda al submit; el padre resuelve el empleado en Eikon.
 */
export function CedulaSearch({
  initialValue = '',
  found,
  isSearching = false,
  onSearch,
}: CedulaSearchProps) {
  const [value, setValue] = useState(initialValue);

  // Sincronizar si initialValue cambia (ej: vino de la URL al cargar)
  useEffect(() => {
    setValue(initialValue);
  }, [initialValue]);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const trimmed = value.trim().replace(/\s+/g, '');
    if (trimmed) onSearch(trimmed);
  };

  return (
    <div className="rounded-md border border-dwn-gray-3 bg-white p-5 shadow-card">
      <label
        htmlFor="cedula-search"
        className="mb-2 block text-[11.5px] font-semibold uppercase tracking-wide text-dwn-gray-2"
      >
        Buscar empleado por cédula o número
      </label>
      <form onSubmit={handleSubmit} className="flex flex-wrap items-stretch gap-2">
        <div
          className={cn(
            'flex h-11 flex-1 items-center gap-2 rounded-md border bg-white px-3.5 transition-all',
            value
              ? 'border-dwn-green ring-4 ring-dwn-green/10'
              : 'border-dwn-gray-3 focus-within:border-dwn-green focus-within:ring-4 focus-within:ring-dwn-green/10',
          )}
        >
          <IdCard
            className={cn(
              'h-4 w-4',
              value ? 'text-dwn-green' : 'text-dwn-gray-2',
            )}
          />
          <input
            id="cedula-search"
            type="search"
            value={value}
            onChange={(e) => setValue(e.target.value)}
            placeholder="Cédula o número de empleado"
            className="w-full bg-transparent text-[15px] font-semibold tracking-wide text-dwn-ink placeholder:text-dwn-gray-2/70 focus:outline-none"
            autoComplete="off"
          />
          {value && (
            <button
              type="button"
              onClick={() => setValue('')}
              className="rounded p-0.5 text-dwn-gray-2 hover:bg-dwn-gray-4"
              aria-label="Limpiar"
            >
              <X className="h-3.5 w-3.5" />
            </button>
          )}
          {found === true && (
            <span className="inline-flex shrink-0 items-center gap-1 text-[11.5px] font-semibold text-dwn-green">
              <CheckCircle2 className="h-3.5 w-3.5" />
              Encontrado
            </span>
          )}
          {found === false && (
            <span className="inline-flex shrink-0 items-center gap-1 text-[11.5px] font-semibold text-dwn-danger">
              Sin resultados
            </span>
          )}
        </div>
        <button
          type="submit"
          disabled={!value.trim() || isSearching}
          className="inline-flex h-11 items-center gap-2 rounded-md bg-dwn-green px-5 text-[13.5px] font-semibold text-white shadow-card hover:bg-dwn-green-dk disabled:cursor-not-allowed disabled:opacity-50"
        >
          {isSearching ? (
            <Loader2 className="h-4 w-4 animate-spin" />
          ) : (
            <Search className="h-4 w-4" />
          )}
          {isSearching ? 'Buscando…' : 'Buscar'}
        </button>
      </form>
      <p className="mt-2 text-[12px] text-dwn-gray-2">
        Aceptás cédula (con o sin guiones, ej.{' '}
        <code className="rounded bg-dwn-gray-4 px-1 py-px font-mono">001-0074069-5</code>) o
        número de empleado (ej.{' '}
        <code className="rounded bg-dwn-gray-4 px-1 py-px font-mono">8</code>).
      </p>
    </div>
  );
}
