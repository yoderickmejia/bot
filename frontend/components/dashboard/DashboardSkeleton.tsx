'use client';

/**
 * Skeleton del dashboard durante el primer fetch. Mantiene la misma estructura
 * de grilla para evitar layout shift cuando llegan los datos.
 */
export function DashboardSkeleton() {
  return (
    <div className="space-y-6">
      {/* Title row */}
      <div className="space-y-2">
        <div className="h-3 w-24 animate-pulse rounded bg-dwn-gray-3" />
        <div className="h-8 w-56 animate-pulse rounded bg-dwn-gray-3" />
        <div className="h-3 w-72 animate-pulse rounded bg-dwn-gray-3" />
      </div>

      {/* KPI grid */}
      <section className="grid grid-cols-1 gap-5 sm:grid-cols-2 xl:grid-cols-4">
        {Array.from({ length: 4 }).map((_, i) => (
          <div
            key={i}
            className="space-y-4 rounded-md border border-dwn-gray-3 bg-white p-5 shadow-card"
          >
            <div className="flex items-start justify-between">
              <div className="h-11 w-11 animate-pulse rounded-md bg-dwn-gray-3" />
              <div className="h-5 w-12 animate-pulse rounded bg-dwn-gray-3" />
            </div>
            <div className="h-3 w-32 animate-pulse rounded bg-dwn-gray-3" />
            <div className="h-9 w-20 animate-pulse rounded bg-dwn-gray-3" />
            <div className="h-px bg-dwn-gray-3" />
            <div className="h-3 w-28 animate-pulse rounded bg-dwn-gray-3" />
          </div>
        ))}
      </section>

      {/* Chart + Last 5 */}
      <section className="grid grid-cols-1 gap-5 xl:grid-cols-[1.6fr_1fr]">
        <div className="space-y-4 rounded-md border border-dwn-gray-3 bg-white p-6 shadow-card">
          <div className="h-5 w-48 animate-pulse rounded bg-dwn-gray-3" />
          <div className="space-y-3">
            {Array.from({ length: 6 }).map((_, i) => (
              <div key={i} className="grid grid-cols-[160px_1fr_56px] items-center gap-4">
                <div className="h-4 w-28 animate-pulse rounded bg-dwn-gray-3" />
                <div className="h-6 animate-pulse rounded bg-dwn-gray-3" />
                <div className="h-4 w-8 animate-pulse rounded bg-dwn-gray-3" />
              </div>
            ))}
          </div>
        </div>
        <div className="space-y-4 rounded-md border border-dwn-gray-3 bg-white p-6 shadow-card">
          <div className="h-5 w-40 animate-pulse rounded bg-dwn-gray-3" />
          {Array.from({ length: 5 }).map((_, i) => (
            <div key={i} className="flex items-center gap-3 border-b border-dwn-gray-3 pb-3 last:border-0">
              <div className="h-10 w-10 animate-pulse rounded-full bg-dwn-gray-3" />
              <div className="flex-1 space-y-1.5">
                <div className="h-4 w-40 animate-pulse rounded bg-dwn-gray-3" />
                <div className="h-3 w-56 animate-pulse rounded bg-dwn-gray-3" />
              </div>
            </div>
          ))}
        </div>
      </section>

      {/* Sucursales */}
      <section className="space-y-4 rounded-md border border-dwn-gray-3 bg-white p-6 shadow-card">
        <div className="h-5 w-56 animate-pulse rounded bg-dwn-gray-3" />
        <div className="grid grid-cols-2 gap-3 md:grid-cols-3 lg:grid-cols-6">
          {Array.from({ length: 6 }).map((_, i) => (
            <div
              key={i}
              className="space-y-3 rounded-md border border-dwn-gray-3 p-4"
            >
              <div className="h-4 w-4 animate-pulse rounded bg-dwn-gray-3" />
              <div className="h-3 w-20 animate-pulse rounded bg-dwn-gray-3" />
              <div className="h-6 w-12 animate-pulse rounded bg-dwn-gray-3" />
              <div className="h-1.5 w-full animate-pulse rounded-full bg-dwn-gray-3" />
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}
