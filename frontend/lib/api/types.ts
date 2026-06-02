/**
 * Tipos compartidos del API. Coinciden 1:1 con los schemas Pydantic del backend.
 * Mantener sincronizado con backend/app/schemas/.
 */

export type EstadoSolicitud = 'pendiente' | 'en_proceso' | 'completada' | 'rechazada';
export type RolAdmin = 'admin' | 'viewer';

// ── Dashboard ──────────────────────────────────────────────────────────────

export interface DashboardKPIs {
  solicitudes_pendientes: number;
  solicitudes_nuevas_hoy: number;
  completadas_hoy: number;
  completadas_ayer: number;
  sesiones_activas_total: number;
  sesiones_autenticadas: number;
  total_empleados: number;
}

export interface SolicitudPorTipo {
  tipo: string;
  completadas: number;
  pendientes: number;
  total: number;
}

export interface SolicitudResumen {
  id: string;
  cedula: string;
  nombre_display: string;
  iniciales: string;
  tipo: string;
  estado: EstadoSolicitud;
  minutos_atras: number;
  creada_en: string;
}

export interface SucursalCount {
  nombre: string;
  total: number;
}

export interface DashboardResponse {
  kpis: DashboardKPIs;
  solicitudes_por_tipo: SolicitudPorTipo[];
  ultimas_solicitudes: SolicitudResumen[];
  sucursales: SucursalCount[];
  sucursales_disponibles: boolean;
  generado_en: string;
}

// ── Sesiones ───────────────────────────────────────────────────────────────

export interface SesionResponse {
  id: string;
  telefono_whatsapp: string;
  cedula: string | null;
  paso: string;
  autenticado: boolean;
  creada_en: string;
  expira_en: string;
  ultimo_mensaje: string;
}

export interface SesionListResponse {
  total: number;
  items: SesionResponse[];
}

export interface SesionEnriched {
  id: string;
  telefono_whatsapp: string;
  cedula: string | null;
  paso: string;
  autenticado: boolean;
  creada_en: string;
  expira_en: string;
  ultimo_mensaje: string;
  minutos_activa: number;
  segundos_para_expirar: number;
  por_expirar: boolean;
  empleado: EmpleadoResumen | null;
  ultimo_mensaje_preview: string | null;
  ultimo_mensaje_rol: 'user' | 'bot' | null;
}

export interface SesionStats {
  activas_ahora: number;
  por_expirar: number;
  tiempo_promedio_minutos: number;
  sesiones_hoy: number;
}

export interface SesionListEnriched {
  total: number;
  items: SesionEnriched[];
  stats: SesionStats;
}

export interface SesionResumen {
  id: string;
  telefono_whatsapp: string;
  paso: string;
  autenticado: boolean;
  creada_en: string;
  expira_en: string;
  segundos_para_expirar: number;
}

export interface HistorialEnriched {
  cedula: string;
  empleado: EmpleadoResumen | null;
  sesion_actual: SesionResumen | null;
  total_mensajes: number;
  total_solicitudes: number;
  mensajes: ConversacionResponse[];
}

// ── Solicitudes ────────────────────────────────────────────────────────────

export interface SolicitudResponse {
  id: string;
  cedula: string;
  tipo: string;
  descripcion: string | null;
  estado: EstadoSolicitud;
  archivo_pdf_path: string | null;
  creada_en: string;
  actualizada_en: string;
}

export interface SolicitudListResponse {
  total: number;
  items: SolicitudResponse[];
}

export interface EmpleadoResumen {
  cedula: string;
  nombre_display: string;
  iniciales: string;
  cargo: string | null;
  departamento: string | null;
  sucursal: string | null;
  telefono_whatsapp: string | null;
  email: string | null;
  fecha_ingreso: string | null;
  numero_empleado: string | null;
}

// Respuesta de GET /empleados/buscar?q= (búsqueda por cédula o número en Eikon)
export interface EmpleadoBusqueda {
  cedula: string;
  numero_empleado: string;
  nombre_display: string;
  nombre: string | null;
  apellido: string | null;
  cargo: string | null;
  departamento: string | null;
  fecha_ingreso: string | null;
}

export interface SolicitudConEmpleado {
  id: string;
  numero_caso?: string | null;
  cedula: string;
  tipo: string;
  descripcion: string | null;
  estado: EstadoSolicitud;
  archivo_pdf_path: string | null;
  tiene_pdf: boolean;
  creada_en: string;
  actualizada_en: string;
  minutos_en_cola: number;
  empleado: EmpleadoResumen | null;
}

export interface SolicitudListEnriched {
  total: number;
  items: SolicitudConEmpleado[];
  counts_por_estado: Record<string, number>;
  limit: number;
  offset: number;
}

export interface SolicitudDetail extends SolicitudConEmpleado {
  solicitudes_anteriores: number;
}

export interface SolicitudesFilters {
  estado?: EstadoSolicitud;
  cedula?: string;
  tipo?: string;
  q?: string;
  limit: number;
  offset: number;
}

// ── Conversaciones ─────────────────────────────────────────────────────────

export interface ConversacionResponse {
  id: string;
  cedula: string;
  telefono_whatsapp: string;
  rol: 'user' | 'bot';
  contenido: string;
  metadata_extra: Record<string, unknown> | null;
  timestamp: string;
}

export interface HistorialResponse {
  cedula: string;
  total_mensajes: number;
  mensajes: ConversacionResponse[];
}
