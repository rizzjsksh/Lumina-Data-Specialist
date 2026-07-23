'use client';

import * as React from 'react';
import { Workflow, Plus, Clock, Zap, ArrowRight, RotateCcw, Trash2, Settings2, Play, X } from 'lucide-react';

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
import { Switch } from '@/components/ui/switch';
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from '@/components/ui/card';
import { useToast } from '@/hooks/use-toast';
import {
  useAutomations,
  useCreateAutomation,
  useUpdateAutomation,
  useDeleteAutomation,
  useRunAutomation,
} from '@/lib/api/hooks';
import type { Automation, AutomationCreate, AutomationUpdate } from '@/lib/api/types';
import { EmptyState } from '@/components/empty-state';
import { ErrorState } from '@/components/error-state';

export default function AutomationsPage() {
  const { toast } = useToast();
  
  const { data: automations = [], isLoading, error, refetch } = useAutomations();
  const createMutation = useCreateAutomation();
  const updateMutation = useUpdateAutomation();
  const deleteMutation = useDeleteAutomation();
  const runMutation = useRunAutomation();
  
  const [showCreateModal, setShowCreateModal] = React.useState(false);
  const [togglingId, setTogglingId] = React.useState<string | null>(null);

  const handleToggle = async (automation: Automation) => {
    setTogglingId(automation.id);
    try {
      await updateMutation.mutateAsync({
        id: automation.id,
        data: { enabled: !automation.enabled },
      });
      toast({ title: automation.enabled ? 'Paused' : 'Activated', description: `${automation.name} is now ${automation.enabled ? 'paused' : 'active'}` });
      refetch();
    } catch (error: any) {
      toast({ title: 'Update failed', description: error.message, variant: 'destructive' });
    } finally {
      setTogglingId(null);
    }
  };

  const handleRun = async (automation: Automation) => {
    try {
      await runMutation.mutateAsync(automation.id);
      toast({ title: 'Automation triggered', description: `${automation.name} is now running` });
      refetch();
    } catch (error: any) {
      toast({ title: 'Run failed', description: error.message, variant: 'destructive' });
    }
  };

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    // In a real app, this would collect form data
    toast({ title: 'Create automation', description: 'Automation creation form would open here' });
    setShowCreateModal(false);
  };

  const handleDelete = async (automation: Automation) => {
    if (!confirm(`Delete ${automation.name}? This action cannot be undone.`)) return;
    
    try {
      await deleteMutation.mutateAsync(automation.id);
      toast({ title: 'Automation deleted', description: `${automation.name} has been removed` });
      refetch();
    } catch (error: any) {
      toast({ title: 'Delete failed', description: error.message, variant: 'destructive' });
    }
  };

  if (isLoading && automations.length === 0) {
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

  if (error && automations.length === 0) {
    return (
      <ErrorState
        title="Failed to load automations"
        message="Unable to fetch automations from the server."
        onRetry={refetch}
      />
    );
  }

  return (
    <div className="p-4 md:p-6 space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <div className="flex items-center gap-2">
            <Workflow className="h-5 w-5 text-primary" />
            <h2 className="text-lg font-semibold">Automations</h2>
          </div>
          <p className="mt-1 text-sm text-muted-foreground">
            Automate reports, alerts, and workflows
          </p>
        </div>
        <Button size="sm" className="gap-1.5" onClick={() => setShowCreateModal(true)}>
          <Plus className="h-3.5 w-3.5" />
          New Automation
        </Button>
      </div>

      {automations.length === 0 ? (
        <EmptyState
          icon={Workflow}
          title="No automations yet"
          description="Create your first automation to streamline repetitive tasks."
          action={{ label: 'Create Automation', onClick: () => setShowCreateModal(true) }}
        />
      ) : (
        <div className="grid gap-4 md:grid-cols-2">
          {automations.map((auto: Automation, i: number) => (
            <Card
              key={auto.id}
              className="border bg-card transition-all hover:shadow-soft animate-fade-in-up"
              style={{ animationDelay: `${i * 40}ms` }}
            >
              <CardHeader>
                <div className="flex items-start justify-between">
                  <div className="flex items-center gap-3">
                    <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-primary/10 text-primary">
                      <Zap className="h-5 w-5" />
                    </div>
                    <div>
                      <CardTitle className="text-sm font-semibold">{auto.name}</CardTitle>
                      <Badge variant={auto.enabled ? 'default' : 'secondary'} className={cn('mt-1 text-[10px]', auto.enabled ? 'text-emerald-600 bg-emerald-500/10' : 'text-muted-foreground')}>
                        {auto.enabled ? 'Active' : 'Paused'}
                      </Badge>
                    </div>
                  </div>
                  <Switch
                    checked={auto.enabled}
                    onCheckedChange={() => handleToggle(auto)}
                    disabled={togglingId === auto.id}
                  />
                </div>
              </CardHeader>
              <CardContent>
                <div className="space-y-2 text-sm">
                  <div className="flex items-center gap-2">
                    <Clock className="h-3.5 w-3.5 text-muted-foreground" />
                    <span className="text-xs font-medium text-muted-foreground">Trigger:</span>
                    <span className="text-xs">{auto.trigger.type}</span>
                  </div>
                  <div className="flex items-center gap-2">
                    <ArrowRight className="h-3.5 w-3.5 text-muted-foreground" />
                    <span className="text-xs font-medium text-muted-foreground">Action:</span>
                    <span className="text-xs">{auto.action.type}</span>
                  </div>
                </div>
                <div className="mt-4 flex items-center gap-2 border-t pt-4">
                  <Button
                    variant="outline"
                    size="sm"
                    className="h-8 text-xs gap-1"
                    onClick={() => handleRun(auto)}
                    disabled={runMutation.isPending}
                  >
                    <Play className="h-3.5 w-3.5" />
                    Run Now
                  </Button>
                  <Button
                    variant="ghost"
                    size="icon"
                    className="h-8 w-8"
                    onClick={() => toast({ title: 'Configure', description: `Opening config for ${auto.name}` })}
                  >
                    <Settings2 className="h-3.5 w-3.5 text-muted-foreground" />
                  </Button>
                  <Button
                    variant="ghost"
                    size="icon"
                    className="h-8 w-8"
                    onClick={() => handleDelete(auto)}
                    disabled={deleteMutation.isPending}
                  >
                    <Trash2 className="h-3.5 w-3.5 text-muted-foreground hover:text-red-500" />
                  </Button>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      )}

      {/* Create Modal */}
      {showCreateModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4">
          <div className="w-full max-w-md rounded-2xl bg-card p-6 shadow-xl animate-fade-in-up">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-lg font-semibold">Create Automation</h2>
              <Button variant="ghost" size="icon" onClick={() => setShowCreateModal(false)}>
                <X className="h-5 w-5" />
              </Button>
            </div>
            <form onSubmit={handleCreate} className="space-y-4">
              <div>
                <label className="text-sm font-medium">Name</label>
                <Input placeholder="Daily revenue report" className="mt-1" required />
              </div>
              <div>
                <label className="text-sm font-medium">Trigger</label>
                <Select>
                  <SelectTrigger className="mt-1">
                    <SelectValue placeholder="Select trigger" />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="schedule">Schedule (cron)</SelectItem>
                    <SelectItem value="event">Event-based</SelectItem>
                    <SelectItem value="webhook">Webhook</SelectItem>
                    <SelectItem value="manual">Manual</SelectItem>
                  </SelectContent>
                </Select>
              </div>
              <div>
                <label className="text-sm font-medium">Action</label>
                <Select>
                  <SelectTrigger className="mt-1">
                    <SelectValue placeholder="Select action" />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="query">Run SQL Query</SelectItem>
                    <SelectItem value="report">Generate Report</SelectItem>
                    <SelectItem value="notification">Send Notification</SelectItem>
                    <SelectItem value="webhook">Call Webhook</SelectItem>
                    <SelectItem value="script">Run Script</SelectItem>
                  </SelectContent>
                </Select>
              </div>
              <div className="pt-4 border-t flex justify-end gap-2">
                <Button type="button" variant="outline" onClick={() => setShowCreateModal(false)}>
                  Cancel
                </Button>
                <Button type="submit" disabled={createMutation.isPending}>
                  {createMutation.isPending ? 'Creating...' : 'Create Automation'}
                </Button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}