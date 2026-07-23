'use client';

import * as React from 'react';
import {
  Lightbulb,
  AlertTriangle,
  Info,
  TrendingUp,
  TrendingDown,
  ShieldAlert,
  ArrowRight,
  Filter,
  RefreshCw,
} from 'lucide-react';

import { cn } from '@/lib/utils';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from '@/components/ui/card';
import { useToast } from '@/hooks/use-toast';
import {
  useInsights,
  useInsightSummary,
} from '@/lib/api/hooks';
import type { Insight, InsightSummary } from '@/lib/api/types';
import { EmptyState } from '@/components/empty-state';
import { ErrorState } from '@/components/error-state';

const severityConfig = {
  critical: { icon: ShieldAlert, color: 'text-red-600', bg: 'bg-red-500/10', border: 'border-red-500/20', badge: 'Critical' },
  warning: { icon: AlertTriangle, color: 'text-amber-600', bg: 'bg-amber-500/10', border: 'border-amber-500/20', badge: 'Warning' },
  info: { icon: Info, color: 'text-blue-600', bg: 'bg-blue-500/10', border: 'border-blue-500/20', badge: 'Info' },
  positive: { icon: TrendingUp, color: 'text-emerald-600', bg: 'bg-emerald-500/10', border: 'border-emerald-500/20', badge: 'Positive' },
};

const CATEGORIES = ['All', 'Anomaly', 'Trend', 'Correlation', 'Recommendation', 'Alert'];

export default function InsightsPage() {
  const { toast } = useToast();
  
  const { data: insights = [], isLoading, error, refetch } = useInsights();
  const { data: summary } = useInsightSummary();
  
  const [filter, setFilter] = React.useState('All');

  if (isLoading && insights.length === 0) {
    return (
      <div className="p-4 md:p-6 space-y-6">
        <div className="animate-pulse space-y-6">
          <div className="h-12 flex items-center gap-4">
            <div className="h-4 w-48 bg-muted rounded" />
            <div className="h-9 w-48 bg-muted rounded ml-auto" />
          </div>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {Array.from({ length: 4 }).map((_, i) => (
              <Card key={i} className="border bg-card animate-pulse">
                <CardContent className="flex items-center gap-3 p-4">
                  <div className="h-10 w-10 rounded-xl bg-muted" />
                  <div>
                    <div className="h-4 w-1/4 bg-muted rounded" />
                    <div className="mt-1 h-8 w-1/2 bg-muted rounded" />
                  </div>
                </CardContent>
              </Card>
            ))}
          </div>
          <div className="space-y-3">
            {Array.from({ length: 5 }).map((_, i) => (
              <Card key={i} className="border bg-card animate-pulse">
                <CardContent className="flex items-start gap-4 p-4">
                  <div className="h-10 w-10 rounded-xl bg-muted" />
                  <div className="flex-1 min-w-0">
                    <div className="h-4 w-3/4 bg-muted rounded" />
                    <div className="mt-1 h-3 w-1/2 bg-muted rounded" />
                    <div className="mt-3 h-3 w-1/4 bg-muted rounded" />
                  </div>
                </CardContent>
              </Card>
            ))}
          </div>
        </div>
      </div>
    );
  }

  if (error && insights.length === 0) {
    return (
      <ErrorState
        title="Failed to load insights"
        message="Unable to fetch insights from the server."
        onRetry={refetch}
      />
    );
  }

  const filtered = filter === 'All' ? insights : insights.filter((i: Insight) => i.category === filter);

  const stats = [
    { label: 'Critical', value: insights.filter((i: Insight) => i.severity === 'critical').length, color: 'text-red-600 bg-red-500/10' },
    { label: 'Warnings', value: insights.filter((i: Insight) => i.severity === 'warning').length, color: 'text-amber-600 bg-amber-500/10' },
    { label: 'Positive', value: insights.filter((i: Insight) => i.severity === 'positive').length, color: 'text-emerald-600 bg-emerald-500/10' },
    { label: 'Info', value: insights.filter((i: Insight) => i.severity === 'info').length, color: 'text-blue-600 bg-blue-500/10' },
  ];

  return (
    <div className="p-4 md:p-6 space-y-6">
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <div className="flex items-center gap-2">
            <Lightbulb className="h-5 w-5 text-primary" />
            <h2 className="text-lg font-semibold">AI-Detected Insights</h2>
          </div>
          <p className="mt-1 text-sm text-muted-foreground">
            Patterns and anomalies automatically surfaced from your data
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Button variant="outline" size="sm" onClick={() => refetch()}>
            <RefreshCw className="h-3.5 w-3.5 mr-1.5" />
            Refresh
          </Button>
        </div>
      </div>

      {/* Summary */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {stats.map((stat) => (
          <Card key={stat.label} className="border bg-card">
            <CardContent className="flex items-center gap-3 p-4">
              <div className={cn('flex h-10 w-10 items-center justify-center rounded-xl', stat.color)}>
                <span className="text-lg font-bold">{stat.value}</span>
              </div>
              <div className="text-sm font-medium text-muted-foreground">{stat.label}</div>
            </CardContent>
          </Card>
        ))}
      </div>

      {/* Category filters */}
      <div className="flex gap-1.5">
        {CATEGORIES.map((cat) => (
          <button
            key={cat}
            onClick={() => setFilter(cat)}
            className={cn(
              'rounded-lg px-3 py-1.5 text-xs font-medium transition-colors',
              filter === cat
                ? 'bg-primary text-primary-foreground'
                : 'border bg-background text-muted-foreground hover:text-foreground'
            )}
          >
            {cat}
          </button>
        ))}
      </div>

      {/* Insights list */}
      <div className="space-y-3">
        {insights.length === 0 && !isLoading ? (
          <EmptyState
            icon={Lightbulb}
            title="No insights yet"
            description="Insights will appear here when patterns are detected in your data."
          />
        ) : filtered.length === 0 && insights.length > 0 ? (
          <div className="flex flex-col items-center justify-center py-20 text-center">
            <div className="flex h-16 w-16 items-center justify-center rounded-2xl bg-muted">
              <Filter className="h-8 w-8 text-muted-foreground" />
            </div>
            <h3 className="mt-4 text-sm font-semibold">No insights match this filter</h3>
            <p className="mt-1 text-sm text-muted-foreground">Try a different category.</p>
          </div>
        ) : (
          filtered.map((insight: Insight, i: number) => {
            const config = severityConfig[insight.severity as keyof typeof severityConfig];
            return (
              <Card
                key={insight.id}
                className={cn('border bg-card transition-all hover:shadow-soft animate-fade-in-up', config.border)}
                style={{ animationDelay: `${i * 40}ms` }}
              >
                <CardContent className="flex items-start gap-4 p-4">
                  <div className={cn('flex h-10 w-10 shrink-0 items-center justify-center rounded-xl', config.bg, config.color)}>
                    <config.icon className="h-5 w-5" />
                  </div>
                  <div className="flex-1 min-w-0">
                    <div className="flex items-start justify-between gap-2">
                      <div>
                        <h3 className="text-sm font-semibold">{insight.title}</h3>
                        <p className="mt-1 text-sm text-muted-foreground">{insight.description}</p>
                      </div>
                      <Badge variant="secondary" className={cn('shrink-0 text-xs', config.bg, config.color)}>
                        {config.badge}
                      </Badge>
                    </div>
                    <div className="mt-3 flex items-center gap-3 text-xs text-muted-foreground">
                      <span className="font-medium">{insight.category}</span>
                      <span>·</span>
                      <span>{insight.created_at ? new Date(insight.created_at).toLocaleDateString() : 'Recent'}</span>
                      <Button variant="ghost" size="sm" className="ml-auto h-7 gap-1 text-xs">
                        Investigate
                        <ArrowRight className="h-3 w-3" />
                      </Button>
                    </div>
                  </div>
                </CardContent>
              </Card>
            );
          }))}
      </div>
    </div>
  );
}