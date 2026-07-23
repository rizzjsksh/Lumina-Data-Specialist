'use client';

import { cn } from '@/lib/utils';
import { type LucideIcon } from 'lucide-react';

interface EmptyStateProps {
  icon: LucideIcon;
  title: string;
  description: string;
  action?: { label: string; onClick?: () => void };
  className?: string;
}

export function EmptyState({ icon: Icon, title, description, action, className }: EmptyStateProps) {
  return (
    <div className={cn('flex flex-col items-center justify-center py-16 text-center animate-fade-in', className)}>
      <div className="relative">
        <div className="flex h-20 w-20 items-center justify-center rounded-3xl bg-muted">
          <Icon className="h-10 w-10 text-muted-foreground/50" />
        </div>
        <div className="absolute -inset-2 -z-10 rounded-3xl bg-gradient-to-br from-primary/5 to-accent/5 blur-xl" />
      </div>
      <h3 className="mt-6 text-base font-semibold">{title}</h3>
      <p className="mt-2 max-w-sm text-sm text-muted-foreground">{description}</p>
      {action && (
        <button
          onClick={action.onClick}
          className="mt-6 rounded-lg bg-primary px-4 py-2 text-sm font-medium text-primary-foreground transition-colors hover:bg-primary/90"
        >
          {action.label}
        </button>
      )}
    </div>
  );
}
