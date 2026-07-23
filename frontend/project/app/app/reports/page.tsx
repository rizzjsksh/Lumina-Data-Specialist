'use client';

import * as React from 'react';
import {
  Search,
  FileText,
  Download,
  CheckCircle2,
  Loader2,
  CalendarClock,
  FileBarChart,
  TrendingUp,
  DollarSign,
  Package,
  Filter,
  X,
} from 'lucide-react';

import { cn } from '@/lib/utils';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Badge } from '@/components/ui/badge';
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from '@/components/ui/card';
import { useToast } from '@/hooks/use-toast';
import {
  useReports,
  useCreateReport,
  useDeleteReport,
  useDownloadReport,
} from '@/lib/api/hooks';
import type { Report, ReportCreate, ReportSchedule } from '@/lib/api/types';
import { EmptyState } from '@/components/empty-state';
import { ErrorState } from '@/components/error-state';

const typeIcons: Record<string, typeof FileText> = {
  'Board Report': FileBarChart,
  'Financial Report': DollarSign,
  'Operations Report': Package,
  'Sales Report': TrendingUp,
};

const statusConfig: Record<string, { icon: typeof CheckCircle2; color: string; spin?: boolean; label: string }> = {
  ready: { icon: CheckCircle2, color: 'text-emerald-600 bg-emerald-500/10', label: 'Ready' },
  generating: { icon: Loader2, color: 'text-amber-600 bg-amber-500/10', spin: true, label: 'Generating' },
  draft: { icon: CalendarClock, color: 'text-indigo-600 bg-indigo-500/10', label: 'Draft' },
  failed: { icon: X, color: 'text-red-600 bg-red-500/10', label: 'Failed' },
};

export default function ReportsPage() {
  const { toast } = useToast();
  
  const { data: reports = [], isLoading, error, refetch } = useReports(1, 20);
  const createReportMutation = useCreateReport();
  const deleteReportMutation = useDeleteReport();
  const downloadReportMutation = useDownloadReport();
  
  const [search, setSearch] = React.useState('');
  const [filter, setFilter] = React.useState('All');
  const [showCreateModal, setShowCreateModal] = React.useState(false);
  const [newReportTitle, setNewReportTitle] = React.useState('');
  const [generatingReportId, setGeneratingReportId] = React.useState<string | null>(null);

  const filtered = reports.filter((r: Report) => {
    const matchesSearch = r.title.toLowerCase().includes(search.toLowerCase());
    const matchesFilter = filter === 'All' || r.type === filter;
    return matchesSearch && matchesFilter;
  });

  const filters = ['All', 'Board Report', 'Financial Report', 'Operations Report', 'Sales Report'];

  const handleCreateReport = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newReportTitle.trim()) return;
    
    try {
      await createReportMutation.mutateAsync({ title: newReportTitle });
      toast({ title: 'Report created', description: 'Your report is being generated' });
      setShowCreateModal(false);
      setNewReportTitle('');
      refetch();
    } catch (error: any) {
      toast({ title: 'Failed to create report', description: error.message, variant: 'destructive' });
    }
  };

  const handleGenerateReport = async (report: Report) => {
    if (report.status !== 'ready') return;
    
    setGeneratingReportId(report.id);
    try {
      // In a real implementation, this would trigger report generation
      toast({ title: 'Generating report', description: `${report.title} is being generated` });
      // Would call a generate endpoint here
      refetch();
    } catch (error: any) {
      toast({ title: 'Generation failed', description: error.message, variant: 'destructive' });
    } finally {
      setGeneratingReportId(null);
    }
  };

  const handleDownload = async (report: Report) => {
    if (report.status !== 'ready') return;
    
    try {
      await downloadReportMutation.mutateAsync(report.id);
      toast({ title: 'Download started', description: `${report.title} is downloading` });
    } catch (error: any) {
      toast({ title: 'Download failed', description: error.message, variant: 'destructive' });
    }
  };

  const handleDelete = async (report: Report) => {
    if (!confirm(`Delete ${report.title}? This action cannot be undone.`)) return;
    
    try {
      await deleteReportMutation.mutateAsync(report.id);
      toast({ title: 'Report deleted', description: `${report.title} has been removed` });
      refetch();
    } catch (error: any) {
      toast({ title: 'Delete failed', description: error.message, variant: 'destructive' });
    }
  };

  const stats = [
    { label: 'Total Reports', value: reports.length, icon: FileText, color: 'indigo' },
    { label: 'Ready', value: reports.filter((r: Report) => r.status === 'ready').length, icon: CheckCircle2, color: 'emerald' },
    { label: 'Generating', value: reports.filter((r: Report) => r.status === 'generating').length, icon: Loader2, color: 'amber' },
    { label: 'Drafts', value: reports.filter((r: Report) => r.status === 'draft').length, icon: CalendarClock, color: 'sky' },
  ];

  if (isLoading && reports.length === 0) {
    return (
      <div className="p-4 md:p-6 space-y-6">
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {Array.from({ length: 4 }).map((_, i) => (
            <Card key={i} className="border bg-card animate-pulse">
              <CardContent className="flex items-center gap-3 p-4">
                <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-muted" />
                <div>
                  <div className="h-4 w-1/4 bg-muted rounded" />
                  <div className="mt-1 h-8 w-1/2 bg-muted rounded" />
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
        <div className="animate-pulse">
          <div className="h-96 rounded-2xl border bg-card" />
        </div>
      </div>
    );
  }

  if (error && reports.length === 0) {
    return (
      <ErrorState
        title="Failed to load reports"
        message="Unable to fetch reports from the server."
        onRetry={refetch}
      />
    );
  }

  return (
    <div className="p-4 md:p-6 space-y-6">
      {/* Stats */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {stats.map((stat) => (
          <Card key={stat.label} className="border bg-card animate-fade-in-up">
            <CardContent className="flex items-center gap-3 p-4">
              <div className={cn('flex h-10 w-10 items-center justify-center rounded-xl', `bg-${stat.color}-500/10`, `text-${stat.color}-600`)}>
                <stat.icon className={cn('h-5 w-5', stat.label === 'Generating' && 'animate-spin')} />
              </div>
              <div>
                <div className="text-2xl font-bold tracking-tight">{stat.value}</div>
                <div className="text-xs text-muted-foreground">{stat.label}</div>
              </div>
            </CardContent>
          </Card>
        ))}
      </div>

      {/* Search & filters */}
      <div className="flex flex-wrap items-center gap-3">
        <div className="relative flex-1 min-w-[200px]">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
          <Input
            placeholder="Search reports..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="h-9 pl-9"
          />
        </div>
        <div className="flex gap-1.5">
          {filters.map((f) => (
            <button
              key={f}
              onClick={() => setFilter(f)}
              className={cn(
                'rounded-lg px-3 py-1.5 text-xs font-medium transition-colors',
                filter === f
                  ? 'bg-primary text-primary-foreground'
                  : 'border bg-background text-muted-foreground hover:text-foreground'
              )}
            >
              {f}
            </button>
          ))}
        </div>
        <div className="ml-auto flex items-center gap-2">
          <Button variant="outline" size="sm" onClick={() => setShowCreateModal(true)}>
            <Filter className="h-3.5 w-3.5 mr-1.5" />
            New Report
          </Button>
        </div>
      </div>

      {/* Reports grid */}
      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
        {reports.length === 0 && !isLoading ? (
          <div className="col-span-full flex flex-col items-center justify-center py-20 text-center">
            <div className="flex h-16 w-16 items-center justify-center rounded-2xl bg-muted">
              <FileText className="h-8 w-8 text-muted-foreground" />
            </div>
            <h3 className="mt-4 text-sm font-semibold">No reports found</h3>
            <p className="mt-1 text-sm text-muted-foreground">Get started by creating your first report.</p>
            <Button className="mt-4" onClick={() => setShowCreateModal(true)}>
              Create Report
            </Button>
          </div>
        ) : (
          filtered.map((report: Report, i: number) => {
            const Icon = typeIcons[report.type] ?? FileText;
            const status = statusConfig[report.status];
            const isGenerating = generatingReportId === report.id;
            
            return (
              <Card
                key={report.id}
                className="group border bg-card transition-all hover:shadow-soft hover:-translate-y-0.5 animate-fade-in-up"
                style={{ animationDelay: `${i * 40}ms` }}
              >
                <CardHeader className="pb-3">
                  <div className="flex items-start justify-between">
                    <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-primary/10 text-primary">
                      <Icon className="h-5 w-5" />
                    </div>
                    <Badge variant="secondary" className={cn('gap-1 text-[10px]', status?.color)}>
                      {status && <status.icon className={cn('h-2.5 w-2.5', status.spin && 'animate-spin')} />}
                      {status?.label || report.status}
                    </Badge>
                  </div>
                  <CardTitle className="mt-3 text-sm font-semibold leading-tight">{report.title}</CardTitle>
                </CardHeader>
                <CardContent className="pt-0">
                  <div className="flex items-center gap-3 text-xs text-muted-foreground">
                    <span>{report.type}</span>
                    <span>·</span>
                    <span className="flex items-center gap-1">
                      <CalendarClock className="h-3 w-3" />
                      {report.created_at ? new Date(report.created_at).toLocaleDateString() : 'Unknown'}
                    </span>
                  </div>
                  <div className="mt-3 flex items-center justify-between border-t pt-3">
                    <div className="text-xs text-muted-foreground">
                      {report.size || '—'}
                    </div>
                    <div className="flex items-center gap-1">
                      <Button
                        variant="ghost"
                        size="icon"
                        className="h-8 w-8 opacity-0 group-hover:opacity-100 transition-opacity"
                        disabled={report.status !== 'ready' || isGenerating}
                        onClick={() => handleDownload(report)}
                      >
                        <Download className="h-3.5 w-3.5" />
                      </Button>
                      <Button
                        variant="ghost"
                        size="icon"
                        className="h-8 w-8 opacity-0 group-hover:opacity-100 transition-opacity"
                        onClick={() => handleGenerateReport(report)}
                        disabled={isGenerating || report.status === 'generating'}
                      >
                        {isGenerating ? (
                          <Loader2 className="h-3.5 w-3.5 animate-spin" />
                        ) : (
                          <Loader2 className="h-3.5 w-3.5" />
                        )}
                      </Button>
                      <Button
                        variant="ghost"
                        size="icon"
                        className="h-8 w-8 opacity-0 group-hover:opacity-100 transition-opacity text-red-500 hover:text-red-600"
                        onClick={() => handleDelete(report)}
                        disabled={deleteReportMutation.isPending}
                      >
                        <X className="h-3.5 w-3.5" />
                      </Button>
                    </div>
                  </div>
                </CardContent>
              </Card>
            );
          }))}
        {filtered.length === 0 && reports.length > 0 && (
          <div className="col-span-full flex flex-col items-center justify-center py-20 text-center">
            <div className="flex h-16 w-16 items-center justify-center rounded-2xl bg-muted">
              <FileText className="h-8 w-8 text-muted-foreground" />
            </div>
            <h3 className="mt-4 text-sm font-semibold">No reports match your filters</h3>
            <p className="mt-1 text-sm text-muted-foreground">Try adjusting your search or filters.</p>
          </div>
        )}
      </div>
    </div>
  );
}