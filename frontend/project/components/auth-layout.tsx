'use client';

import Link from 'next/link';
import { Sparkles } from 'lucide-react';
import { ThemeToggle } from '@/components/theme-toggle';

export function AuthLayout({ children }: { children: React.ReactNode }) {
  return (
    <div className="flex min-h-screen flex-col lg:flex-row">
      {/* Left panel — branding */}
      <div className="relative hidden flex-1 flex-col justify-between overflow-hidden bg-gradient-to-br from-indigo-600 via-indigo-700 to-indigo-900 p-12 lg:flex">
        <div className="absolute inset-0 bg-grid opacity-10" />
        <div className="absolute -right-20 top-20 h-72 w-72 rounded-full bg-emerald-400/20 blur-3xl" />
        <div className="absolute -left-10 bottom-20 h-64 w-64 rounded-full bg-indigo-400/20 blur-3xl" />

        <Link href="/" className="relative flex items-center gap-2.5 text-white">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-white/15 backdrop-blur-sm">
            <Sparkles className="h-5 w-5 text-white" />
          </div>
          <div className="flex flex-col">
            <span className="text-sm font-semibold tracking-tight">Lumina</span>
            <span className="text-[10px] text-indigo-200 -mt-0.5">AI Data Analyst</span>
          </div>
        </Link>

        <div className="relative max-w-md">
          <h2 className="text-3xl font-bold tracking-tight text-white">
            Your AI data analyst that thinks, reasons, and delivers insights.
          </h2>
          <p className="mt-4 text-indigo-200">
            Connect your data, ask questions in plain English, and get answers in seconds.
          </p>
          <div className="mt-8 space-y-3">
            {[
              'Multi-step AI reasoning with full transparency',
              'Connect PostgreSQL, Snowflake, BigQuery & more',
              'Generate dashboards, reports, and forecasts instantly',
            ].map((item) => (
              <div key={item} className="flex items-center gap-3 text-indigo-100">
                <div className="flex h-5 w-5 items-center justify-center rounded-full bg-emerald-400 text-xs text-white">
                  ✓
                </div>
                <span className="text-sm">{item}</span>
              </div>
            ))}
          </div>
        </div>

        <div className="relative flex items-center gap-3 text-indigo-200">
          <div className="flex -space-x-2">
            {[
              'https://images.pexels.com/photos/774909/pexels-photo-774909.jpeg?auto=compress&cs=tinysrgb&w=100',
              'https://images.pexels.com/photos/220457/pexels-photo-220457.jpeg?auto=compress&cs=tinysrgb&w=100',
              'https://images.pexels.com/photos/1239291/pexels-photo-1239291.jpeg?auto=compress&cs=tinysrgb&w=100',
              'https://images.pexels.com/photos/614810/pexels-photo-614810.jpeg?auto=compress&cs=tinysrgb&w=100',
            ].map((src, i) => (
              <img
                key={i}
                src={src}
                alt=""
                className="h-8 w-8 rounded-full border-2 border-indigo-700 object-cover"
              />
            ))}
          </div>
          <span className="text-sm">Trusted by 500+ data-driven teams</span>
        </div>
      </div>

      {/* Right panel — form */}
      <div className="flex flex-1 items-center justify-center p-6 md:p-12">
        <div className="w-full max-w-sm">
          <div className="mb-8 flex items-center justify-between">
            <Link href="/" className="flex items-center gap-2.5 lg:hidden">
              <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-indigo-500 to-indigo-600">
                <Sparkles className="h-5 w-5 text-white" />
              </div>
              <span className="text-sm font-semibold">Lumina</span>
            </Link>
            <div className="ml-auto">
              <ThemeToggle />
            </div>
          </div>
          {children}
        </div>
      </div>
    </div>
  );
}
