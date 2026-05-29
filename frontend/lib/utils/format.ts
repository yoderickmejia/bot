import { format } from 'date-fns';
import { es } from 'date-fns/locale';

/**
 * Saludo según la hora del día.
 */
export function getGreeting(): string {
  const hour = new Date().getHours();
  if (hour < 12) return 'Buen día';
  if (hour < 19) return 'Buenas tardes';
  return 'Buenas noches';
}

/**
 * "lunes, 19 de mayo de 2026" → capitalizado en la primera letra del día.
 */
export function formatDateLong(date: Date): string {
  const s = format(date, "EEEE, d 'de' MMMM 'de' yyyy", { locale: es });
  return s.charAt(0).toUpperCase() + s.slice(1);
}

/**
 * "09:42 a. m." en formato 12h.
 */
export function formatTime12h(date: Date): string {
  return format(date, 'hh:mm a', { locale: es });
}

/**
 * Tiempo relativo corto: "recién", "5 min", "2 h 14 min", "3 d".
 */
export function formatMinutesAgo(minutes: number): string {
  if (minutes < 1) return 'recién';
  if (minutes < 60) return `${minutes} min`;
  const hours = Math.floor(minutes / 60);
  const mins = minutes % 60;
  if (hours < 24) {
    return mins > 0 ? `${hours} h ${mins.toString().padStart(2, '0')} min` : `${hours} h`;
  }
  const days = Math.floor(hours / 24);
  return `${days} d`;
}

/**
 * ID corto desde un UUID: "SOL-XXXXXX" usando los primeros 6 chars del UUID.
 * Útil para mostrar referencias humanas a solicitudes.
 */
export function shortRef(prefix: string, id: string): string {
  return `${prefix}-${id.slice(0, 6).toUpperCase()}`;
}

/**
 * Capitaliza cada palabra de un string (Title Case).
 */
export function titleCase(s: string): string {
  return s
    .toLowerCase()
    .split(/\s+/)
    .map((w) => (w.length > 0 ? w[0]!.toUpperCase() + w.slice(1) : w))
    .join(' ');
}

/**
 * Formatea un teléfono dominicano: "+1 809 442-1786".
 * Acepta varios formatos de entrada (con/sin +, con/sin código país).
 */
export function formatPhoneDominican(phone: string): string {
  const digits = phone.replace(/\D/g, '');
  let n = digits;
  if (digits.length === 10) n = '1' + digits;
  if (n.length === 11 && n.startsWith('1')) {
    return `+1 ${n.slice(1, 4)} ${n.slice(4, 7)}-${n.slice(7, 11)}`;
  }
  return phone;
}

/**
 * Formatea una cédula dominicana: "001-1234567-8".
 */
export function formatCedulaDominican(cedula: string): string {
  const digits = cedula.replace(/\D/g, '');
  if (digits.length === 11) {
    return `${digits.slice(0, 3)}-${digits.slice(3, 10)}-${digits.slice(10)}`;
  }
  return cedula;
}

/**
 * Cuenta regresiva tipo timer: "03:42" o "1h 23:45".
 * Si segundos <= 0 retorna "00:00".
 */
export function formatCountdown(seconds: number): string {
  if (seconds <= 0) return '00:00';
  const hours = Math.floor(seconds / 3600);
  const mins = Math.floor((seconds % 3600) / 60);
  const secs = seconds % 60;
  const mm = mins.toString().padStart(2, '0');
  const ss = secs.toString().padStart(2, '0');
  if (hours > 0) return `${hours}h ${mm}:${ss}`;
  return `${mm}:${ss}`;
}
