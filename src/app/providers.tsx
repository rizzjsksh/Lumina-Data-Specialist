// @/app/providers.tsx
'use client';

import { type ReactNode } from 'react';
import { QueryProvider } from '@/providers/QueryProvider';
import { ThemeProvider } from '@/providers/ThemeProvider';
import { AuthProvider } from '@/providers/AuthProvider';
import { SessionProvider } from '@/providers/SessionProvider';
import { OrganizationProvider } from '@/providers/OrganizationProvider';
import { Toaster } from '@/components/ui/toaster';

interface ProvidersProps {
  children: ReactNode;
}

export function Providers({ children }: ProvidersProps) {
  return (
    <QueryProvider>
      <ThemeProvider
        attribute="class"
        defaultTheme="system"
        enableSystem
        disableTransitionOnChange
      >
        <AuthProvider>
          <SessionProvider>
            <OrganizationProvider>
              {children}
              <Toaster />
            </OrganizationProvider>
          </SessionProvider>
        </AuthProvider>
      </ThemeProvider>
    </QueryProvider>
  );
}