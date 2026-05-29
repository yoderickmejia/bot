'use client';

import { useState, type ReactNode } from 'react';

import { ProtectedRoute } from '@/components/auth/ProtectedRoute';
import { Header } from '@/components/layout/Header';
import { MobileNav } from '@/components/layout/MobileNav';
import { Sidebar } from '@/components/layout/Sidebar';

/**
 * Layout principal del portal admin (rutas autenticadas).
 *
 * - Wrapper ProtectedRoute exige sesión activa
 * - Desktop (lg+): sidebar inline a la izquierda, contenido a la derecha
 * - Mobile (<lg): sidebar oculto, accesible vía hamburger → Sheet drawer
 * - Padding del main responsive: 16px mobile, 24px sm, 32px lg
 */
export default function DashboardLayout({ children }: { children: ReactNode }) {
  const [mobileNavOpen, setMobileNavOpen] = useState(false);

  return (
    <ProtectedRoute>
      <div className="flex min-h-screen bg-dwn-gray-4">
        {/* Sidebar desktop (inline) */}
        <div className="hidden lg:block">
          <Sidebar />
        </div>

        {/* Sidebar mobile (drawer) */}
        <MobileNav open={mobileNavOpen} onOpenChange={setMobileNavOpen} />

        {/* Área principal */}
        <div className="flex min-w-0 flex-1 flex-col">
          <Header onMenuClick={() => setMobileNavOpen(true)} />
          <main className="flex-1 space-y-6 px-4 py-6 sm:px-6 lg:p-8">{children}</main>
        </div>
      </div>
    </ProtectedRoute>
  );
}
