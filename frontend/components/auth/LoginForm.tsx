'use client';

import { useState } from 'react';
import Link from 'next/link';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { toast } from 'sonner';
import { ArrowRight, Eye, EyeOff, Lock, Mail, ShieldAlert } from 'lucide-react';

import { useAuth } from '@/lib/auth/AuthContext';
import { extractApiErrorMessage } from '@/lib/api/client';
import { cn } from '@/lib/utils';

const loginSchema = z.object({
  email: z
    .string()
    .min(1, 'El correo es requerido')
    .email('Formato de correo inválido'),
  password: z.string().min(1, 'La contraseña es requerida'),
  remember: z.boolean().default(true),
});

type LoginFormValues = z.infer<typeof loginSchema>;

/**
 * Formulario de login del portal admin. Replica el diseño de
 * /frontend/design/01-login.html (panel derecho).
 *
 * El cookie httpOnly se setea automáticamente por el backend en la respuesta
 * exitosa del POST /login. Este componente nunca ve el JWT.
 */
export function LoginForm() {
  const { login } = useAuth();
  const [showPassword, setShowPassword] = useState(false);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<LoginFormValues>({
    resolver: zodResolver(loginSchema),
    defaultValues: { email: '', password: '', remember: true },
  });

  const onSubmit = async (values: LoginFormValues) => {
    try {
      await login(values.email, values.password);
      // En caso de éxito, AuthContext navega a /dashboard automáticamente.
    } catch (error) {
      toast.error(extractApiErrorMessage(error), {
        description: 'Verificá tus credenciales e intentá de nuevo.',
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
            Acceso restringido
          </span>
        </div>
        <h2 className="text-[28px] font-bold tracking-tight text-dwn-ink">
          Iniciar sesión
        </h2>
        <p className="mt-2 text-[14.5px] text-dwn-gray-2">
          Ingrese con su correo corporativo de Dominican Watchman.
        </p>
      </div>

      {/* Formulario */}
      <form onSubmit={handleSubmit(onSubmit)} className="space-y-5" noValidate>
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
          <div className="mb-1.5 flex items-center justify-between">
            <label
              htmlFor="password"
              className="block text-[13px] font-semibold text-dwn-ink-2"
            >
              Contraseña
            </label>
            <button
              type="button"
              className="text-[12.5px] font-medium text-dwn-green hover:text-dwn-green-dk"
              onClick={() =>
                toast.info('Contactá a TI para restablecer tu contraseña.')
              }
            >
              ¿Olvidó su contraseña?
            </button>
          </div>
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
              autoComplete="current-password"
              placeholder="••••••••••"
              disabled={isSubmitting}
              {...register('password')}
              className={cn(
                'w-full bg-transparent text-[14.5px] text-dwn-ink placeholder:text-dwn-gray-2/70 focus:outline-none disabled:cursor-not-allowed',
                !showPassword && 'tracking-widest',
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
          {errors.password && (
            <p className="mt-1.5 text-[12px] font-medium text-dwn-danger">
              {errors.password.message}
            </p>
          )}
        </div>

        {/* Remember me */}
        <div className="flex items-center justify-between pt-1">
          <label className="flex cursor-pointer select-none items-center gap-2.5">
            <span className="relative inline-block h-[18px] w-[18px]">
              <input
                type="checkbox"
                {...register('remember')}
                className="peer absolute inset-0 cursor-pointer opacity-0"
              />
              <span className="absolute inset-0 rounded border border-dwn-gray-3 bg-white transition-colors peer-checked:border-dwn-green peer-checked:bg-dwn-green" />
              <svg
                className="absolute inset-0 m-auto h-3 w-3 text-white opacity-0 transition-opacity peer-checked:opacity-100"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth="3"
                strokeLinecap="round"
                strokeLinejoin="round"
                aria-hidden
              >
                <polyline points="20 6 9 17 4 12" />
              </svg>
            </span>
            <span className="text-[13.5px] text-dwn-ink-2">
              Mantener mi sesión iniciada
            </span>
          </label>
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
              <span>Iniciando sesión…</span>
            </>
          ) : (
            <>
              <span>Iniciar sesión</span>
              <ArrowRight className="h-4 w-4 transition-transform group-hover:translate-x-0.5" />
            </>
          )}
        </button>

        {/* Link a registro */}
        <p className="pt-1 text-center text-[13.5px] text-dwn-ink-2">
          ¿No tenés cuenta?{' '}
          <Link
            href="/registro"
            className="font-semibold text-dwn-green hover:text-dwn-green-dk"
          >
            Registrate
          </Link>
        </p>

        {/* Aviso de seguridad */}
        <div className="flex items-center gap-3 pt-2 text-[12px] text-dwn-gray-2">
          <ShieldAlert className="h-3.5 w-3.5 shrink-0 text-dwn-gold-dk" />
          <span>
            El acceso a este portal está restringido al personal autorizado de RRHH.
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
