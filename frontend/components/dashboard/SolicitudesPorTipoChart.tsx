'use client';

import type { SolicitudPorTipo } from '@/lib/api/types';

/**
 * Gráfico horizontal de solicitudes por tipo. Cada fila muestra completadas
 * (verde) + pendientes (gold) sobre un fondo gris. La escala se calcula
 * dinámicamente desde el dataset.
 *
 * Replica /frontend/design/02-dashboard.html sección "Solicitudes por tipo".
 */
export function SolicitudesPorTipoChart({ data }: { data: SolicitudPorTipo[] }) {
  // Escala: máximo redondeado hacia arriba a un número "lindo"
  const maxTotal = Math.max(...data.map((d) => d.total), 1);
  const scale = niceScale(maxTotal);

  const totalSolicitudes = data.reduce((sum, d) => sum + d.total, 0);

  return (
    <div className="rounded-md border border-dwn-gray-3 bg-white p-6 shadow-card">
      <div className="mb-1 flex items-start justify-between gap-4">
        <div>
          <h2 className="text-[16px] font-semibold text-dwn-ink">
            Solicitudes por tipo
          </h2>
          <p className="mt-0.5 text-[13px] text-dwn-gray-2">
            Top {data.length} · {totalSolicitudes} solicitudes totales
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-x-3 gap-y-1">
          <Legend color="green" label="Completadas" />
          <Legend color="gold" label="Pendientes" />
        </div>
      </div>

      <div className="mt-6">
        {data.length === 0 ? (
          <div className="grid h-32 place-items-center text-[13px] text-dwn-gray-2">
            Aún no hay solicitudes registradas.
          </div>
        ) : (
          <div className="space-y-4">
            {data.map((row) => (
              <ChartRow key={row.tipo} row={row} scale={scale} />
            ))}
          </div>
        )}

        {data.length > 0 && <ChartAxis scale={scale} />}
      </div>
    </div>
  );
}

function ChartRow({ row, scale }: { row: SolicitudPorTipo; scale: number }) {
  const completadasPct = (row.completadas / scale) * 100;
  const pendientesPct = (row.pendientes / scale) * 100;

  return (
    <div className="grid grid-cols-[110px_1fr_44px] items-center gap-3 sm:grid-cols-[160px_1fr_56px] sm:gap-4">
      <div className="truncate text-[13px] font-medium text-dwn-ink-2" title={row.tipo}>
        {row.tipo}
      </div>
      <div className="relative h-6 rounded bg-dwn-gray-4">
        {row.completadas > 0 && (
          <div
            className="absolute inset-y-0 left-0 flex h-full items-center rounded bg-dwn-green pl-2 text-[11px] font-semibold text-white"
            style={{ width: `${completadasPct}%` }}
          >
            {row.completadas > 0 && completadasPct > 6 ? row.completadas : ''}
          </div>
        )}
        {row.pendientes > 0 && (
          <div
            className="absolute inset-y-0 h-full rounded bg-dwn-gold"
            style={{ left: `${completadasPct}%`, width: `${pendientesPct}%` }}
          />
        )}
      </div>
      <div className="text-right text-[13px] font-semibold tabular-nums text-dwn-ink">
        {row.total}
      </div>
    </div>
  );
}

function ChartAxis({ scale }: { scale: number }) {
  const ticks = [0, 0.25, 0.5, 0.75, 1].map((t) => Math.round(scale * t));
  return (
    <div className="mt-5 grid grid-cols-[110px_1fr_44px] gap-3 sm:grid-cols-[160px_1fr_56px] sm:gap-4">
      <div />
      <div className="relative h-5 text-[11px] text-dwn-gray-2">
        {ticks.map((value, i) => (
          <span
            key={i}
            className="absolute -translate-x-1/2"
            style={{ left: `${(i / (ticks.length - 1)) * 100}%` }}
          >
            {value}
          </span>
        ))}
      </div>
      <div />
    </div>
  );
}

function Legend({ color, label }: { color: 'green' | 'gold'; label: string }) {
  // Clases completas (Tailwind JIT no resuelve interpolaciones dinámicas)
  const swatch = color === 'green' ? 'bg-dwn-green' : 'bg-dwn-gold';
  return (
    <span className="inline-flex items-center gap-1.5 text-[12px] text-dwn-gray-2">
      <span className={`h-2.5 w-2.5 rounded-sm ${swatch}`} />
      {label}
    </span>
  );
}

/** Redondea hacia arriba a un valor "lindo" para usar como escala del gráfico. */
function niceScale(max: number): number {
  if (max <= 10) return 10;
  if (max <= 25) return 25;
  if (max <= 50) return 50;
  if (max <= 100) return 100;
  if (max <= 250) return 250;
  if (max <= 500) return 500;
  return Math.ceil(max / 100) * 100;
}
