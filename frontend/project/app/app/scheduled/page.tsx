'use client';

import * as React from 'react';
import { CalendarClock, Plus, Users, FileText, Mail, Sheet, RotateCcw, Trash2, Settings2, Play, X } from 'lucide-react';

import { cn } from '@/lib/utils';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Input } from '@/components/ui/input';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from '@/components/ui/card';
import { useToast } from '@/hooks/use-toast';
import {
  useScheduledReports,
  useCreateScheduledReport,
  useDeleteScheduledReport,
} from '@/lib/api/hooks';
import type { ScheduledReport, ScheduledReportCreate } from '@/lib/api/types';
import { EmptyState } from '@/components/empty-state';
import { ErrorState } from '@/components/error-state';

const formatIcons: Record<string, typeof FileText> = {
  PDF: FileText,
  Email: Mail,
  Excel: Sheet,
};

export default function ScheduledReportsPage() {
  const { toast } = useToast();
  
  const { data: reports = [], isLoading, error, refetch } = useScheduledReports();
  const createMutation = useCreateScheduledReport();
  const deleteMutation = useDeleteScheduledReport();
  
  const [showCreateModal, setShowCreateModal] = React.useState(false);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    // In a real app, this would collect form data
    toast({ title: 'Create scheduled report', description: 'Scheduled report creation form would open here' });
    setShowCreateModal(false);
  };

  const handleRun = async (report: ScheduledReport) => {
    try {
      // This would call a run endpoint
      toast({ title: 'Report triggered', description: `${report.name} generation started` });
      refetch();
    } catch (error: any) {
      toast({ title: 'Run failed', description: error.message, variant: 'destructive' });
    }
  };

  const handleDelete = async (report: ScheduledReport) => {
    if (!confirm(`Delete ${report.name}? This action cannot be undone.`)) return;
    
    try {
      await deleteMutation.mutateAsync(report.id);
      toast({ title: 'Schedule deleted', description: `${report.name} has been removed` });
      refetch();
    } catch (error: any) {
      toast({ title: 'Delete failed', description: error.message, variant: 'destructive' });
    }
  };

  if (isLoading && reports.length === 0) {
    return (
      <div className="p-4 md:p-6 space-y-6">
        <div className="animate-pulse space-y-6">
          <div className="h-12 flex items-center gap-4">
            <div className="h-4 w-48 bg-muted rounded" />
            <div className="h-9 w-48 bg-muted rounded ml-auto" />
          </div>
          <div className="grid gap-4 md:grid-cols-2">
            {Array.from({ length: 4 }).map((_, i) => (
              <Card key={i} className="border bg-card animate-pulse">
                <CardHeader className="h-20 bg-muted" />
                <CardContent className="h-16 bg-muted" />
              </Card>
            ))}
          </div>
        </div>
      </div>
    );
  }

  if (error && reports.length === 0) {
    return (
      <ErrorState
        title="Failed to load scheduled reports"
        message="Unable to fetch scheduled reports from the server."
        onRetry={refetch}
      />
    );
  }

  return (
    <div className="p-4 md:p-6 space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <div className="flex items-center gap-2">
            <CalendarClock className="h-5 w-5 text-primary" />
            <h2 className="text-lg font-semibold">Scheduled Reports</h2>
          </div>
          <p className="mt-1 text-sm text-muted-foreground">
            Manage recurring report delivery
          </p>
        </div>
        <Button size="sm" className="gap-1.5" onClick={() => setShowCreateModal(true)}>
          <Plus className="h-3.5 w-3.5" />
          New Schedule
        </Button>
      </div>

      {reports.length === 0 ? (
        <EmptyState
          icon={CalendarClock}
          title="No scheduled reports yet"
          description="Create your first scheduled report to automate delivery."
          action={{ label: 'Create Schedule', onClick: () => setShowCreateModal(true) }}
        />
      ) : (
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {reports.map((report: ScheduledReport, i: number) => {
            const Icon = formatIcons[report.format] ?? FileText;
            return (
              <Card
                key={report.id}
                className="border bg-card transition-all hover:shadow-soft animate-fade-in-up"
                style={{ animationDelay: `${i * 40}ms` }}
              >
                <CardHeader>
                  <div className="flex items-start justify-between">
                    <div className="flex items-center gap-3">
                      <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-primary/10 text-primary">
                        <Icon className="h-5 w-5" />
                      </div>
                      <div>
                        <CardTitle className="text-sm font-semibold">{report.name}</CardTitle>
                        <Badge variant="secondary" className="mt-1 text-[10px]">{report.format}</Badge>
                      </div>
                    </div>
                  </div>
                </CardHeader>
                <CardContent>
                  <div className="space-y-2 text-sm">
                    <div className="flex items-center justify-between">
                      <span className="text-xs font-medium text-muted-foreground">Schedule</span>
                      <span className="text-xs">{report.schedule.frequency}{report.schedule.cron_expression ? ` (${report.schedule.cron_expression})` : ''}</span>
                    </div>
                    <div className="flex items-center justify-between">
                      <span className="text-xs font-medium text-muted-foreground flex items-center gap-1">
                        <Users className="h-3 w-3" />
                        Recipients
                      </span>
                      <span className="text-xs">{report.recipients.length} people</span>
                    </div>
                    <div className="flex items-center justify-between border-t pt-2">
                      <span className="text-xs font-medium text-muted-foreground">Next run</span>
                      <Badge variant="secondary" className="text-xs bg-indigo-500/10 text-indigo-600">
                        {report.next_generation_at ? new Date(report.next_generation_at).toLocaleString() : 'Pending'}
                      </Badge>
                    </div>
                    <div className="flex items-center justify-between border-t pt-2">
                      <Button
                        variant="outline"
                        size="sm"
                        className="h-8 text-xs gap-1"
                        onClick={() => handleRun(report)}
                      >
                        <Play className="h-3.5 w-3.5" />
                        Run Now
                      </Button>
                      <Button
                        variant="ghost"
                        size="icon"
                        className="h-8 w-8"
                        onClick={() => toast({ title: 'Configure', description: `Opening config for ${report.name}` })}
                      >
                        <Settings2 className="h-3.5 w-3.5 text-muted-foreground" />
                      </Button>
                      <Button
                        variant="ghost"
                        size="icon"
                        className="h-8 w-8"
                        onClick={() => handleDelete(report)}
                        disabled={deleteMutation.isPending}
                      >
                        <Trash2 className="h-3.5 w-3.5 text-muted-foreground hover:text-red-500" />
                      </Button>
                    </div>
                  </div>
                </CardContent>
              </Card>
            );
          })}
        </div>
      )}

      {/* Create Modal */}
      {showCreateModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4">
          <div className="w-full max-w-md rounded-2xl bg-card p-6 shadow-xl animate-fade-in-up">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-lg font-semibold">Create Scheduled Report</h2>
              <Button variant="ghost" size="icon" onClick={() => setShowCreateModal(false)}>
                <X className="h-5 w-5" />
              </Button>
            </div>
            <form onSubmit={handleCreate} className="space-y-4">
              <div>
                <label className="text-sm font-medium">Report Name</label>
                <Input placeholder="Monthly Revenue Report" className="mt-1" required />
              </div>
              <div>
                <label className="text-sm font-medium">Report Template</label>
                <Select>
                  <SelectTrigger className="mt-1">
                    <SelectValue placeholder="Select a report template" />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="revenue">Revenue Report</SelectItem>
                    <SelectItem value="customers">Customer Analytics</SelectItem>
                    <SelectItem value="churn">Churn Analysis</SelectItem>
                    <SelectItem value="custom">Custom Report</SelectItem>
                  </SelectContent>
                </Select>
              </div>
              <div>
                <label className="text-sm font-medium">Schedule</label>
                <Select>
                  <SelectTrigger className="mt-1">
                    <SelectValue placeholder="Select frequency" />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="daily">Daily</SelectItem>
                    <SelectItem value="weekly">Weekly</SelectItem>
                    <SelectItem value="monthly">Monthly</SelectItem>
                    <SelectItem value="cron">Custom (cron)</SelectItem>
                  </SelectContent>
                </Select>
              </div>
              <div>
                <label className="text-sm font-medium">Format</label>
                <Select>
                  <SelectTrigger className="mt-1">
                    <SelectValue placeholder="Select format" />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="pdf">PDF</SelectItem>
                    <SelectItem value="excel">Excel</SelectItem>
                    <SelectItem value="csv">CSV</SelectItem>
                  </SelectContent>
                </Select>
              </div>
              <div>
                <label className="text-sm font-medium">Recipients</label>
                <Input placeholder="email1@company.com, email2@company.com" className="mt-1" />
              </div>
              <div className="pt-4 border-t flex justify-end gap-2">
                <Button type="button" variant="outline" onClick={() => setShowCreateModal(false)}>
                  Cancel
                </Button>
                <Button type="submit" disabled={createMutation.isPending}>
                  {createMutation.isPending ? 'Creating...' : 'Create Schedule'}
                </Button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}