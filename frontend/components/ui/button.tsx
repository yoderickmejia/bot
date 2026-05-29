'use client';

import * as React from 'react';
import { Slot } from '@radix-ui/react-slot';
import { cva, type VariantProps } from 'class-variance-authority';

import { cn } from '@/lib/utils';

const buttonVariants = cva(
  'inline-flex items-center justify-center gap-2 whitespace-nowrap rounded-md font-semibold ring-offset-background transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-dwn-green focus-visible:ring-offset-2 disabled:pointer-events-none disabled:opacity-50',
  {
    variants: {
      variant: {
        default: 'bg-dwn-green text-white hover:bg-dwn-green-dk shadow-card',
        secondary: 'bg-dwn-gray-4 text-dwn-ink hover:bg-dwn-gray-3',
        outline:
          'border border-dwn-gray-3 bg-white text-dwn-ink-2 hover:bg-dwn-gray-4',
        ghost: 'text-dwn-ink-2 hover:bg-dwn-gray-4',
        destructive: 'bg-dwn-danger text-white hover:bg-dwn-danger-dk',
        link: 'text-dwn-green underline-offset-4 hover:text-dwn-green-dk hover:underline',
      },
      size: {
        default: 'h-10 px-4 text-[14px]',
        sm: 'h-9 px-3 text-[13px]',
        lg: 'h-12 px-6 text-[15px]',
        icon: 'h-10 w-10',
      },
    },
    defaultVariants: {
      variant: 'default',
      size: 'default',
    },
  },
);

export interface ButtonProps
  extends React.ButtonHTMLAttributes<HTMLButtonElement>,
    VariantProps<typeof buttonVariants> {
  asChild?: boolean;
}

const Button = React.forwardRef<HTMLButtonElement, ButtonProps>(
  ({ className, variant, size, asChild = false, ...props }, ref) => {
    const Comp = asChild ? Slot : 'button';
    return (
      <Comp
        className={cn(buttonVariants({ variant, size, className }))}
        ref={ref}
        {...props}
      />
    );
  },
);
Button.displayName = 'Button';

export { Button, buttonVariants };
