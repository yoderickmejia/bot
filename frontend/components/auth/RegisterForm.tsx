'use client';

import { useState } from 'react';
import Link from 'next/link';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { toast } from 'sonner';
import {
  ArrowRight,
  Eye,
  EyeOff,
  Lock,
  Mail,
  ShieldAlert,
  User,
} from 'lucide-react';

import { useAuth } from '@/lib/auth/AuthContext';
import { extractApiErrorMessage } from '@/lib/api/client';
import { cn } from '@/lib/utils';

/**
 * Dominios corporativos permitidos. Debe coincidir con
 * REGISTRO_DOMINIOS_PERMITIDOS del backend. Esta validación es solo UX:
 * la autoritativa corre en el servidor (schema RegisterRequest).
 */
const DOMINIOS_PERMITIDOS = ['dwn.com.do', 'a24.com.do'] as const;

const PASSWORD_MIN_LEN = 10;

const registerSchema = z.object({
  nombre: z
    .string()
    .trim()
    .min(3, 'El nombre completo debe tener al menos 3 caracteres')
    .max(255, 'El nombre es demasiado largo'),
  email: z
    .string()
    .min(1, 'El correo es requerido')
    .email('Formato de correo inválido')
    .refine(
      (val) => {
        const dominio = val.toLowerCase().split('@')[1];
        return DOMINIOS_PERMITIDOS.includes(
          dominio as (typeof DOMINIOS_PERMITIDOS)[number],
        );
      },
      {
        message: `Solo correos de: ${DOMINIOS_PERMITIDOS.join(', ')}`,
      },
    ),
  password: z
    .string()
    .min(PASSWORD_MIN_LEN, `Mínimo ${PASSWORD_MIN_LEN} caracteres`)
    .regex(/[a-z]/, 'Debe incluir una letra minúscula')
    .regex(/[A-Z]/, 'Debe incluir una letra mayúscula')
    .regex(/\d/, 'Debe incluir un número'),
});

type RegisterFormValues = z.infer<typeof registerSchema>;

/** Calcula una puntuación 0–4 de fortaleza de la contraseña para el medidor. */
function passwordScore(pw: string): number {
  let score = 0;
  if (pw.length >= PASSWORD_MIN_LEN) score++;
  if (/[a-z]/.test(pw)) score++;
  if (/[A-Z]/.test(pw)) score++;
  if (/\d/.test(pw)) score++;
  if (pw.length >= 14 && /[^A-Za-z0-9]/.test(pw)) score = Math.min(score + 1, 4);
  return score;
}

const STRENGTH_META = [
  { label: '', color: '' },
  { label: 'Muy débil', color: 'bg-dwn-danger' },
  { label: 'Débil', color: 'bg-dwn-gold-dk' },
  { label: 'Aceptable', color: 'bg-dwn-gold' },
  { label: 'Fuerte', color: 'bg-dwn-green' },
] as const;

/**
 * Formulario de registro del portal admin. Mismo lenguaje visual que LoginForm.
 *
 * La cuenta queda activa al instante (sin verificación por email) y el backend
 * hace auto-login: setea la cookie httpOnly y el AuthContext navega a /dashboard.
 * Este componente nunca ve el JWT.
 */
export function RegisterForm() {
  const { register: registerAccount } = useAuth();
  const [showPassword, setShowPassword] = useState(false);

  const {
    register,
    handleSubmit,
    watch,
    formState: { errors, isSubmitting },
  } = useForm<RegisterFormValues>({
    resolver: zodResolver(registerSchema),
    mode: 'onChange',
    defaultValues: { nombre: '', email: '', password: '' },
  });

  const passwordValue = watch('password') ?? '';
  const score = passwordScore(passwordValue);
  const meta = STRENGTH_META[score] ?? STRENGTH_META[0];

  const onSubmit = async (values: RegisterFormValues) => {
    try {
      await registerAccount(values.nombre, values.email, values.password);
      // En caso de éxito, AuthContext navega a /dashboard automáticamente.
    } catch (error) {
      toast.error(extractApiErrorMessage(error), {
        description: 'Revisá los datos e intentá nuevamente.',
      });
    }
  };

  return (
    <div className="w-full max-w-[420px]">
      {/* Encabezado */}
      <div className="mb-8">
        <div className="mb-4 flex items-center gap-3">
          <div className="h-px w-8 bg-dwn-gold" />
          <span className="text-[11px] font-semibold uppercase tracking-[0.22em] text-dwn-gold">
            Crear cuenta
          </span>
        </div>
        <h2 className="text-[28px] font-bold tracking-tight text-dwn-ink">
          Registrarse
        </h2>
        <p className="mt-2 text-[14.5px] text-dwn-gray-2">
          Use su correo corporativo de Dominican Watchman para solicitar acceso.
        </p>
      </div>

      {/* Formulario */}
      <form onSubmit={handleSubmit(onSubmit)} className="space-y-5" noValidate>
        {/* Nombre */}
        <div>
          <label
            htmlFor="nombre"
            className="mb-1.5 block text-[13px] font-semibold text-dwn-ink-2"
          >
            Nombre completo
          </label>
          <div
            className={cn(
              'flex h-11 items-center gap-2 rounded-md border bg-white px-3.5 transition-all',
              'focus-within:border-dwn-green focus-within:shadow-field',
              errors.nombre ? 'border-dwn-danger' : 'border-dwn-gray-3',
            )}
          >
            <User className="h-4 w-4 shrink-0 text-dwn-gray-2" />
            <input
              id="nombre"
              type="text"
              autoComplete="name"
              placeholder="Juana Pérez"
              disabled={isSubmitting}
              {...register('nombre')}
              className="w-full bg-transparent text-[14.5px] text-dwn-ink placeholder:text-dwn-gray-2/70 focus:outline-none disabled:cursor-not-allowed"
            />
          </div>
          {errors.nombre && (
            <p className="mt-1.5 text-[12px] font-medium text-dwn-danger">
              {errors.nombre.message}
            </p>
          )}
        </div>

        {/* Email */}
        <div>
          <label
            htmlFor="email"
            className="mb-1.5 block text-[13px] font-semibold text-dwn-ink-2"
          >
            Correo corporativo
          </label>
          <div
            className={cn(
              'flex h-11 items-center gap-2 rounded-md border bg-white px-3.5 transition-all',
              'focus-within:border-dwn-green focus-within:shadow-field',
              errors.email ? 'border-dwn-danger' : 'border-dwn-gray-3',
            )}
          >
            <Mail className="h-4 w-4 shrink-0 text-dwn-gray-2" />
            <input
              id="email"
              type="email"
              autoComplete="email"
              placeholder="nombre.apellido@dwn.com.do"
              disabled={isSubmitting}
              {...register('email')}
              className="w-full bg-transparent text-[14.5px] text-dwn-ink placeholder:text-dwn-gray-2/70 focus:outline-none disabled:cursor-not-allowed"
            />
          </div>
          {errors.email && (
            <p className="mt-1.5 text-[12px] font-medium text-dwn-danger">
              {errors.email.message}
            </p>
          )}
        </div>

        {/* Password */}
        <div>
          <label
            htmlFor="password"
            className="mb-1.5 block text-[13px] font-semibold text-dwn-ink-2"
          >
            Contraseña
          </label>
          <div
            className={cn(
              'flex h-11 items-center gap-2 rounded-md border bg-white px-3.5 transition-all',
              'focus-within:border-dwn-green focus-within:shadow-field',
              errors.password ? 'border-dwn-danger' : 'border-dwn-gray-3',
            )}
          >
            <Lock className="h-4 w-4 shrink-0 text-dwn-gray-2" />
            <input
              id="password"
              type={showPassword ? 'text' : 'password'}
              autoComplete="new-password"
              placeholder="Mínimo 10 caracteres"
              disabled={isSubmitting}
              {...register('password')}
              className={cn(
                'w-full bg-transparent text-[14.5px] text-dwn-ink placeholder:text-dwn-gray-2/70 focus:outline-none disabled:cursor-not-allowed',
                !showPassword && passwordValue && 'tracking-widest',
              )}
            />
            <button
              type="button"
              onClick={() => setShowPassword((v) => !v)}
              aria-label={showPassword ? 'Ocultar contraseña' : 'Mostrar contraseña'}
              className="text-dwn-gray-2 hover:text-dwn-ink-2"
            >
              {showPassword ? (
                <EyeOff className="h-4 w-4" />
              ) : (
                <Eye className="h-4 w-4" />
              )}
            </button>
          </div>

          {/* Medidor de fortaleza */}
          {passwordValue && (
            <div className="mt-2" aria-live="polite">
              <div className="flex gap-1.5">
                {[1, 2, 3, 4].map((i) => (
                  <span
                    key={i}
                    className={cn(
                      'h-1.5 flex-1 rounded-full transition-colors',
                      i <= score ? meta.color : 'bg-dwn-gray-3',
                    )}
                  />
                ))}
              </div>
              {meta.label && (
                <p className="mt-1 text-[12px] font-medium text-dwn-gray-2">
                  Fortaleza: {meta.label}
                </p>
              )}
            </div>
          )}

          {errors.password && (
            <p className="mt-1.5 text-[12px] font-medium text-dwn-danger">
              {errors.password.message}
            </p>
          )}
        </div>

        {/* Submit */}
        <button
          type="submit"
          disabled={isSubmitting}
          className="group relative inline-flex h-12 w-full items-center justify-center gap-2 rounded-md bg-dwn-green text-[15px] font-semibold text-white shadow-card transition-colors hover:bg-dwn-green-dk disabled:cursor-not-allowed disabled:opacity-70"
        >
          {isSubmitting ? (
            <>
              <span
                className="inline-block h-4 w-4 animate-spin rounded-full border-2 border-white/30 border-t-white"
                aria-hidden
              />
              <span>Creando cuenta…</span>
            </>
          ) : (
            <>
              <span>Crear cuenta</span>
              <ArrowRight className="h-4 w-4 transition-transform group-hover:translate-x-0.5" />
            </>
          )}
        </button>

        {/* Link a login */}
        <p className="pt-1 text-center text-[13.5px] text-dwn-ink-2">
          ¿Ya tenés cuenta?{' '}
          <Link
            href="/login"
            className="font-semibold text-dwn-green hover:text-dwn-green-dk"
          >
            Iniciá sesión
          </Link>
        </p>

        {/* Aviso de seguridad */}
        <div className="flex items-center gap-3 pt-2 text-[12px] text-dwn-gray-2">
          <ShieldAlert className="h-3.5 w-3.5 shrink-0 text-dwn-gold-dk" />
          <span>
            El registro está limitado al personal autorizado con correo corporativo.
          </span>
        </div>
      </form>

      {/* Divisor decorativo */}
      <div className="mt-10 flex items-center gap-3">
        <div className="h-px flex-1 bg-dwn-gray-3" />
        <span className="text-[11px] font-semibold uppercase tracking-[0.18em] text-dwn-gray-2">
          RHRobot · v1.0
        </span>
        <div className="h-px flex-1 bg-dwn-gray-3" />
      </div>
    </div>
  );
}
