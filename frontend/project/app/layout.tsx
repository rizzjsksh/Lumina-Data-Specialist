import './globals.css';
import type { Metadata } from 'next';
import { ThemeProvider } from '@/components/theme-provider';
import { Toaster } from '@/components/ui/toaster';
import { Toaster as SonnerToaster } from '@/components/ui/sonner';
import { Providers } from '@/lib/api/providers';

export const metadata: Metadata = {
  title: 'Lumina AI Data Analyst',
  description:
    'Your AI Data Analyst that thinks, reasons, and delivers business insights. Connect your data, ask questions in plain English, and let AI analyze, visualize, explain, and recommend business actions.',
  openGraph: {
    title: 'Lumina AI Data Analyst',
    description:
      'Your AI Data Analyst that thinks, reasons, and delivers business insights.',
    type: 'website',
  },
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" suppressHydrationWarning>
      <head>
        <link rel="preconnect" href="https://fonts.googleapis.com" />
        <link rel="preconnect" href="https://fonts.gstatic.com" crossOrigin="anonymous" />
        <link
          href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap"
          rel="stylesheet"
        />
      </head>
      <body className="font-sans antialiased" suppressHydrationWarning>
        <ThemeProvider
          attribute="class"
          defaultTheme="light"
          enableSystem
          disableTransitionOnChange
        >
          <Providers>
            {children}
            <Toaster />
            <SonnerToaster />
          </Providers>
        </ThemeProvider>
      </body>
    </html>
  );
}