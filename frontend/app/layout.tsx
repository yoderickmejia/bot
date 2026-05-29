import type { Metadata } from 'next';
import { Inter } from 'next/font/google';

import { Providers } from './providers';
import './globals.css';

const inter = Inter({
  subsets: ['latin'],
  variable: '--font-inter',
  weight: ['400', '500', '600', '700'],
  display: 'swap',
});

export const metadata: Metadata = {
  title: 'Portal RHRobot · Dominican Watchman National',
  description: 'Portal administrativo del chatbot de Recursos Humanos',
  robots: { index: false, follow: false },
};

/**
 * Root layout. Único Server Component de la aplicación.
 * Toda la lógica e interactividad ocurre dentro de <Providers>.
 */
export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="es" className={inter.variable}>
      <body>
        <Providers>{children}</Providers>
      </body>
    </html>
  );
}
