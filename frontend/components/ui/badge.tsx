import * as React from 'react';
import { cva, type VariantProps } from 'class-variance-authority';

import { cn } from '@/lib/utils';

/**
 * Badges para estados (pendiente, en_proceso, completada, rechazada) y roles
 * (admin, viewer). Variantes mapeadas a la paleta DWN.
 *
 * Por defecto los badges son uppercase + tracking — para badges no-uppercase
 * (ej: contadores en sidebar) usar variant="count".
 */
const badgeVariants = cva(
  'inline-flex items-center gap-1 rounded font-semibold',
  {
    variants: {
      variant: {
        default: 'bg-dwn-gray-4 text-dwn-gray-2 px-1.5 py-px text-[10.5px] uppercase tracking-wide',
        admin: 'bg-dwn-green-lt text-dwn-green px-1.5 py-px text-[10.5px] uppercase tracking-wide',
        viewer: 'bg-dwn-gold-lt text-dwn-gold-dk px-1.5 py-px text-[10.5px] uppercase tracking-wide',
        gold: 'bg-dwn-gold-lt text-dwn-gold-dk px-1.5 py-px text-[10.5px] uppercase tracking-wide',
        success: 'bg-dwn-green-lt text-dwn-green px-1.5 py-px text-[10.5px] uppercase tracking-wide',
        info: 'bg-dwn-info-lt text-dwn-info px-1.5 py-px text-[10.5px] uppercase tracking-wide',
        danger: 'bg-dwn-danger-lt text-dwn-danger px-1.5 py-px text-[10.5px] uppercase tracking-wide',
        count:
          'inline-flex items-center justify-center min-w-[22px] h-5 px-1.5 text-[11px] rounded-full',
      },
    },
    defaultVariants: { variant: 'default' },
  },
);

export interface BadgeProps
  extends React.HTMLAttributes<HTMLSpanElement>,
    VariantProps<typeof badgeVariants> {}

function Badge({ className, variant, ...props }: BadgeProps) {
  return <span className={cn(badgeVariants({ variant }), className)} {...props} />;
}

export { Badge, badgeVariants };
