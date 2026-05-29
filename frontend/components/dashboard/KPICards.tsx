'use client';

import Link from 'next/link';
import {
  Activity,
  ArrowRight,
  ArrowUpRight,
  Building2,
  CheckCircle2,
  Clock3,
  Users,
} from 'lucide-react';

import { Badge } from '@/components/ui/badge';
import type { DashboardKPIs } from '@/lib/api/types';

/**
 * Grilla de 4 KPI cards del dashboard.
 * Replica /frontend/design/02-dashboard.html sección "KPI grid".
 */
export function KPIGrid({ kpis }: { kpis: DashboardKPIs }) {
  return (
    <section className="grid grid-cols-1 gap-5 sm:grid-cols-2 xl:grid-cols-4">
      <KPIPendientes
        count={kpis.solicitudes_pendientes}
        nuevasHoy={kpis.solicitudes_nuevas_hoy}
      />
      <KPICompletadas
        hoy={kpis.completadas_hoy}
        ayer={kpis.completadas_ayer}
      />
      <KPISesiones
        total={kpis.sesiones_activas_total}
        autenticadas={kpis.sesiones_autenticadas}
      />
      <KPIEmpleados total={kpis.total_empleados} />
    </section>
  );
}

// ── Cards individuales ──────────────────────────────────────────────────────

function KPIShell({ children }: { children: React.ReactNode }) {
  return (
    <div className="rounded-md border border-dwn-gray-3 bg-white p-5 shadow-card">
      {children}
    </div>
  );
}

function KPIPendientes({ count, nuevasHoy }: { count: number; nuevasHoy: number }) {
  return (
    <KPIShell>
      <div className="flex items-start justify-between">
        <div className="grid h-11 w-11 place-items-center rounded-md bg-dwn-gold-lt text-dwn-gold-dk ring-1 ring-inset ring-dwn-ink/[0.04]">
          <Clock3 className="h-[22px] w-[22px]" />
        </div>
        {nuevasHoy > 0 && (
          <Badge variant="gold">
            <ArrowUpRight className="h-3 w-3" />+{nuevasHoy}
          </Badge>
        )}
      </div>
      <div className="mt-5 text-[13px] font-medium text-dwn-gray-2">
        Solicitudes pendientes
      </div>
      <div className="mt-1 flex items-baseline gap-2">
        <div className="text-[34px] font-bold leading-none tracking-tight text-dwn-ink">
          {count}
        </div>
        <span className="text-[12px] text-dwn-gray-2">
          {nuevasHoy === 1 ? '1 nueva hoy' : `${nuevasHoy} nuevas hoy`}
        </span>
      </div>
      <div className="mt-4 h-px bg-dwn-gray-3" />
      <Link
        href="/solicitudes?estado=pendiente"
        className="mt-3 inline-flex items-center gap-1.5 text-[12.5px] font-semibold text-dwn-green hover:text-dwn-green-dk"
      >
        Atender ahora <ArrowRight className="h-3.5 w-3.5" />
      </Link>
    </KPIShell>
  );
}

function KPICompletadas({ hoy, ayer }: { hoy: number; ayer: number }) {
  // Porcentaje hoy vs ayer (cap a 100 para la barra)
  const deltaPct = ayer === 0 ? (hoy > 0 ? 100 : 0) : Math.round(((hoy - ayer) / ayer) * 100);
  const progresoPct = Math.min(100, Math.max(0, ayer === 0 ? (hoy > 0 ? 100 : 0) : (hoy / Math.max(ayer, 1)) * 100));

  return (
    <KPIShell>
      <div className="flex items-start justify-between">
        <div className="grid h-11 w-11 place-items-center rounded-md bg-dwn-green-lt text-dwn-green ring-1 ring-inset ring-dwn-ink/[0.04]">
          <CheckCircle2 className="h-[22px] w-[22px]" />
        </div>
        {deltaPct !== 0 && (
          <Badge variant={deltaPct > 0 ? 'success' : 'danger'}>
            <ArrowUpRight
              className={`h-3 w-3 ${deltaPct < 0 ? 'rotate-90' : ''}`}
            />
            {deltaPct > 0 ? '+' : ''}
            {deltaPct}%
          </Badge>
        )}
      </div>
      <div className="mt-5 text-[13px] font-medium text-dwn-gray-2">
        Completadas hoy
      </div>
      <div className="mt-1 flex items-baseline gap-2">
        <div className="text-[34px] font-bold leading-none tracking-tight text-dwn-ink">
          {hoy}
        </div>
        <span className="text-[12px] text-dwn-gray-2">
          {ayer === 1 ? '1 ayer' : `${ayer} ayer`}
        </span>
      </div>
      <div className="mt-4 h-px bg-dwn-gray-3" />
      <div className="mt-3 flex items-center gap-2">
        <div className="h-1.5 flex-1 overflow-hidden rounded-full bg-dwn-gray-3">
          <div
            className="h-full rounded-full bg-dwn-green transition-all"
            style={{ width: `${progresoPct}%` }}
          />
        </div>
        <span className="text-[11.5px] font-semibold text-dwn-gray-2 tabular-nums">
          {Math.round(progresoPct)}%
        </span>
      </div>
    </KPIShell>
  );
}

function KPISesiones({ total, autenticadas }: { total: number; autenticadas: number }) {
  return (
    <KPIShell>
      <div className="flex items-start justify-between">
        <div className="grid h-11 w-11 place-items-center rounded-md bg-dwn-green-lt text-dwn-green ring-1 ring-inset ring-dwn-ink/[0.04]">
          <Activity className="h-[22px] w-[22px]" />
        </div>
        <span className="inline-flex items-center gap-1.5 rounded-full border border-dwn-green-lt bg-white px-2 py-0.5 text-[11.5px] font-semibold text-dwn-green">
          <span className="relative flex h-1.5 w-1.5">
            <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-dwn-green opacity-70" />
            <span className="relative inline-flex h-1.5 w-1.5 rounded-full bg-dwn-green" />
          </span>
          En vivo
        </span>
      </div>
      <div className="mt-5 text-[13px] font-medium text-dwn-gray-2">Sesiones activas</div>
      <div className="mt-1 flex items-baseline gap-2">
        <div className="text-[34px] font-bold leading-none tracking-tight text-dwn-ink">
          {total}
        </div>
        <span className="text-[12px] text-dwn-gray-2">
          {autenticadas === 1 ? '1 autenticada' : `${autenticadas} autenticadas`}
        </span>
      </div>
      <div className="mt-4 h-px bg-dwn-gray-3" />
      <Link
        href="/sesiones"
        className="mt-3 inline-flex items-center gap-1.5 text-[12.5px] font-semibold text-dwn-green hover:text-dwn-green-dk"
      >
        Ver sesiones <ArrowRight className="h-3.5 w-3.5" />
      </Link>
    </KPIShell>
  );
}

function KPIEmpleados({ total }: { total: number }) {
  return (
    <KPIShell>
      <div className="flex items-start justify-between">
        <div className="grid h-11 w-11 place-items-center rounded-md bg-dwn-gray-4 text-dwn-gray-2 ring-1 ring-inset ring-dwn-ink/[0.04]">
          <Users className="h-[22px] w-[22px]" />
        </div>
        <Badge variant="default">
          <Building2 className="h-3 w-3" />
          SQL Server
        </Badge>
      </div>
      <div className="mt-5 text-[13px] font-medium text-dwn-gray-2">Total empleados</div>
      <div className="mt-1 flex items-baseline gap-2">
        <div className="text-[34px] font-bold leading-none tracking-tight text-dwn-ink">
          {total.toLocaleString('es-DO')}
        </div>
        <span className="text-[12px] text-dwn-gray-2">activos</span>
      </div>
      <div className="mt-4 h-px bg-dwn-gray-3" />
      <div className="mt-3 text-[11.5px] text-dwn-gray-2">
        Origen: <span className="font-semibold text-dwn-ink-2">qa_eikon_lab.empleados</span>
      </div>
    </KPIShell>
  );
}
