// @/app/layout.tsx
import type { Metadata, Viewport } from 'next';
import { Inter, Geist_Mono, Geist } from 'next/font/google';
import './globals.css';

const inter = Inter({
  subsets: ['latin'],
  variable: '--font-sans',
  display: 'swap',
  fallback: ['system-ui', 'sans-serif'],
});

const geistSans = Geist({
  subsets: ['latin'],
  variable: '--font-sans',
  display: 'swap',
  fallback: ['system-ui', 'sans-serif'],
});

const geistMono = Geist_Mono({
  subsets: ['latin'],
  variable: '--font-mono',
  display: 'swap',
  fallback: ['monospace'],
});

export const metadata: Metadata = {
  title: {
    default: 'Lumina - Enterprise AI Data Analyst Platform',
    template: '%s | Lumina',
  },
  description: 'Enterprise AI Data Analyst Platform combining AI Chat, SQL Workspace, Python Workspace, Dashboard Analytics, Reports, and File Management.',
  keywords: ['AI', 'Data Analysis', 'SQL', 'Python', 'Dashboard', 'Reports', 'Enterprise'],
  authors: [{ name: 'Lumina Team' }],
  creator: 'Lumina',
  publisher: 'Lumina',
  robots: {
    index: true,
    follow: true,
    googleBot: {
      index: true,
      follow: true,
      'max-video-preview': -1,
      'max-image-preview': 'large',
      'max-snippet': -1,
    },
  },
  openGraph: {
    type: 'website',
    locale: 'en_US',
    url: 'https://lumina.ai',
    siteName: 'Lumina',
    title: 'Lumina - Enterprise AI Data Analyst Platform',
    description: 'Enterprise AI Data Analyst Platform combining AI Chat, SQL Workspace, Python Workspace, Dashboard Analytics, Reports, and File Management.',
    images: [
      {
        url: '/og-image.png',
        width: 1200,
        height: 630,
        alt: 'Lumina Platform',
      },
    ],
  },
  twitter: {
    card: 'summary_large_image',
    title: 'Lumina - Enterprise AI Data Analyst Platform',
    description: 'Enterprise AI Data Analyst Platform combining AI Chat, SQL Workspace, Python Workspace, Dashboard Analytics, Reports, and File Management.',
    images: ['/og-image.png'],
  },
  verification: {
    google: 'google-site-verification-code',
  },
};

export const viewport: Viewport = {
  themeColor: [
    { media: '(prefers-color-scheme: light)', color: 'hsl(var(--background))' },
    { media: '(prefers-color-scheme: dark)', color: 'hsl(var(--background))' },
  ],
  colorScheme: 'dark',
  width: 'device-width',
  initialScale: 1,
  maximumScale: 5,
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
        <link rel="dns-prefetch" href="https://api.lumina.ai" />
        <link rel="dns-prefetch" href="https://supabase.lumina.ai" />
      </head>
      <body
        className={`${inter.variable} ${geistSans.variable} ${geistMono.variable} font-sans antialiased bg-background text-foreground`}
      >
        {children}
      </body>
    </html>
  );
}