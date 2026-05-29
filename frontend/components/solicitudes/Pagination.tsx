'use client';

import { ChevronLeft, ChevronRight } from 'lucide-react';

import { cn } from '@/lib/utils';

interface PaginationProps {
  total: number;
  limit: number;
  offset: number;
  onOffsetChange: (offset: number) => void;
}

export function Pagination({ total, limit, offset, onOffsetChange }: PaginationProps) {
  const totalPages = Math.max(1, Math.ceil(total / limit));
  const currentPage = Math.floor(offset / limit) + 1;
  const firstItem = total === 0 ? 0 : offset + 1;
  const lastItem = Math.min(offset + limit, total);

  const canPrev = offset > 0;
  const canNext = offset + limit < total;

  return (
    <div className="flex flex-wrap items-center justify-between gap-3 rounded-md border border-dwn-gray-3 bg-white px-4 py-3 shadow-card">
      <p className="text-[13px] text-dwn-gray-2">
        Mostrando{' '}
        <span className="font-semibold text-dwn-ink tabular-nums">
          {firstItem}–{lastItem}
        </span>{' '}
        de <span className="font-semibold text-dwn-ink tabular-nums">{total}</span>
      </p>

      <div className="flex items-center gap-2">
        <button
          type="button"
          onClick={() => onOffsetChange(Math.max(0, offset - limit))}
          disabled={!canPrev}
          className={cn(
            'inline-flex h-9 items-center gap-1 rounded-md border border-dwn-gray-3 bg-white px-3 text-[12.5px] font-medium text-dwn-ink-2 transition-colors',
            canPrev ? 'hover:bg-dwn-gray-4' : 'cursor-not-allowed opacity-50',
          )}
        >
          <ChevronLeft className="h-3.5 w-3.5" />
          Anterior
        </button>
        <span className="px-2 text-[13px] text-dwn-gray-2 tabular-nums">
          Página{' '}
          <span className="font-semibold text-dwn-ink">{currentPage}</span> de{' '}
          <span className="font-semibold text-dwn-ink">{totalPages}</span>
        </span>
        <button
          type="button"
          onClick={() => onOffsetChange(offset + limit)}
          disabled={!canNext}
          className={cn(
            'inline-flex h-9 items-center gap-1 rounded-md border border-dwn-gray-3 bg-white px-3 text-[12.5px] font-medium text-dwn-ink-2 transition-colors',
            canNext ? 'hover:bg-dwn-gray-4' : 'cursor-not-allowed opacity-50',
          )}
        >
          Siguiente
          <ChevronRight className="h-3.5 w-3.5" />
        </button>
      </div>
    </div>
  );
}
