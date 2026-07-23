'use client';

import * as React from 'react';
import { CheckCircle2, AlertCircle, XCircle, Plus, Settings2, Search, RotateCcw, Link2 } from 'lucide-react';

import { cn } from '@/lib/utils';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Badge } from '@/components/ui/badge';
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@/components/ui/card';
import { useToast } from '@/hooks/use-toast';
import {
  useDataSources,
  useCreateDataSource,
  useUpdateDataSource,
  useDeleteDataSource,
  useAvailableConnectors,
} from '@/lib/api/hooks';
import type { DataSource, DataSourceCreate, DataSourceUpdate, ConnectorMetadata } from '@/lib/api/types';
import { EmptyState } from '@/components/empty-state';
import { ErrorState } from '@/components/error-state';

const statusConfig = {
  connected: { icon: CheckCircle2, label: 'Connected', color: 'text-emerald-600 bg-emerald-500/10', spin: false },
  disconnected: { icon: XCircle, label: 'Disconnected', color: 'text-muted-foreground bg-muted', spin: false },
  error: { icon: AlertCircle, label: 'Error', color: 'text-red-600 bg-red-500/10', spin: false },
  syncing: { icon: AlertCircle, label: 'Syncing', color: 'text-amber-600 bg-amber-500/10', spin: true },
  connecting: { icon: AlertCircle, label: 'Connecting', color: 'text-amber-600 bg-amber-500/10', spin: true },
};

const CONNECTOR_ICONS: Record<string, string> = {
  snowflake: '❄️',
  postgresql: '🐘',
  mysql: '🐬',
  oracle: '🔶',
  redshift: '🔴',
  bigquery: '🔍',
  sqlserver: '📊',
  salesforce: '☁️',
  hubspot: '🟠',
  workday: '💼',
  google_analytics: '📈',
  microsoft_dynamics: '🪟',
  powerbi: '📊',
  tableau: '📉',
};

export default function DataSourcesPage() {
  const { toast } = useToast();
  
  const { data: sources = [], isLoading, error, refetch } = useDataSources();
  const { data: connectors = [] } = useAvailableConnectors();
  const createMutation = useCreateDataSource();
  const updateMutation = useUpdateDataSource();
  const deleteMutation = useDeleteDataSource();
  
  const [search, setSearch] = React.useState('');
  const [showAddModal, setShowAddModal] = React.useState(false);
  const [selectedConnector, setSelectedConnector] = React.useState<ConnectorMetadata | null>(null);
  const [connectingSourceId, setConnectingSourceId] = React.useState<string | null>(null);

  const filtered = sources.filter((d) =>
    d.name.toLowerCase().includes(search.toLowerCase())
  );

  const connectedCount = sources.filter((d) => d.status === 'connected').length;

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedConnector) return;
    
    try {
      await createMutation.mutateAsync({
        name: selectedConnector.name,
        type: selectedConnector.id,
        config: {}, // Would collect config in a real form
      });
      toast({ title: 'Data source added', description: `${selectedConnector.name} is being configured` });
      setShowAddModal(false);
      setSelectedConnector(null);
      refetch();
    } catch (error: any) {
      toast({ title: 'Failed to add source', description: error.message, variant: 'destructive' });
    }
  };

  const handleConnect = async (source: DataSource) => {
    setConnectingSourceId(source.id);
    try {
      await updateMutation.mutateAsync({ id: source.id, data: { status: 'connecting' } });
      // In real implementation, this would trigger actual connection
      toast({ title: 'Connecting...', description: `Establishing connection to ${source.name}` });
      // Simulate connection for demo
      setTimeout(() => {
        updateMutation.mutate({ id: source.id, data: { status: 'connected', last_sync_at: new Date().toISOString() } });
        toast({ title: 'Connected', description: `${source.name} is now connected` });
        refetch();
      }, 2000);
    } catch (error: any) {
      toast({ title: 'Connection failed', description: error.message, variant: 'destructive' });
    } finally {
      setConnectingSourceId(null);
    }
  };

  const handleRetry = async (source: DataSource) => {
    await handleConnect(source);
  };

  const handleConfigure = (source: DataSource) => {
    toast({ title: 'Configure', description: `Opening configuration for ${source.name}` });
  };

  const handleDelete = async (source: DataSource) => {
    if (!confirm(`Delete ${source.name}? This action cannot be undone.`)) return;
    
    try {
      await deleteMutation.mutateAsync(source.id);
      toast({ title: 'Source deleted', description: `${source.name} has been removed` });
      refetch();
    } catch (error: any) {
      toast({ title: 'Delete failed', description: error.message, variant: 'destructive' });
    }
  };

  if (isLoading) {
    return (
      <div className="p-4 md:p-6 space-y-6">
        <div className="animate-pulse space-y-6">
          <div className="h-12 flex items-center gap-4">
            <div className="h-4 w-48 bg-muted rounded" />
            <div className="h-9 w-48 bg-muted rounded" />
            <div className="h-9 w-32 bg-muted rounded ml-auto" />
          </div>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {Array.from({ length: 6 }).map((_, i) => (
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

  if (error && sources.length === 0) {
    return (
      <ErrorState
        title="Failed to load data sources"
        message="Unable to fetch data sources from the server."
        onRetry={refetch}
      />
    );
  }

  return (
    <div className="p-4 md:p-6 space-y-6">
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <p className="text-sm text-muted-foreground">
            {connectedCount} of {sources.length} sources connected
          </p>
        </div>
        <div className="flex items-center gap-2">
          <div className="relative">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
            <Input
              placeholder="Search sources..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="h-9 w-48 pl-9"
            />
          </div>
          <Button size="sm" className="h-9 gap-2" onClick={() => setShowAddModal(true)}>
            <Plus className="h-3.5 w-3.5" />
            Add Source
          </Button>
        </div>
      </div>

      {/* Grid */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {sources.length === 0 ? (
          <div className="col-span-full flex flex-col items-center justify-center py-20 text-center">
            <div className="flex h-16 w-16 items-center justify-center rounded-2xl bg-muted">
              <Link2 className="h-8 w-8 text-muted-foreground" />
            </div>
            <h3 className="mt-4 text-sm font-semibold">No data sources yet</h3>
            <p className="mt-1 text-sm text-muted-foreground">Connect your first data source to start analyzing.</p>
            <Button className="mt-4" onClick={() => setShowAddModal(true)}>
              Add Your First Source
            </Button>
          </div>
        ) : (
          filtered.map((source, i) => {
            const status = statusConfig[source.status as keyof typeof statusConfig] || statusConfig.disconnected;
            const isConnecting = connectingSourceId === source.id;
            const ConnectorIcon = CONNECTOR_ICONS[source.type] || '📦';
            
            return (
              <Card
                key={source.id}
                className="group border bg-card transition-all hover:shadow-soft animate-fade-in-up"
                style={{ animationDelay: `${i * 40}ms` }}
              >
                <CardHeader>
                  <div className="flex items-start justify-between">
                    <div className="flex items-center gap-3">
                      <div className="flex h-11 w-11 items-center justify-center rounded-xl border bg-muted/50 text-2xl">
                        {ConnectorIcon}
                      </div>
                      <div>
                        <CardTitle className="text-sm font-semibold">{source.name}</CardTitle>
                        <CardDescription className="text-xs">{source.description || `${source.type} data source`}</CardDescription>
                      </div>
                    </div>
                    <Badge variant="secondary" className={cn('gap-1 text-[10px]', status.color)}>
                      <status.icon className={cn('h-2.5 w-2.5', status.spin && 'animate-spin')} />
                      {status.label}
                    </Badge>
                  </div>
                </CardHeader>
                <CardContent>
                  <div className="flex items-center justify-between border-t pt-3">
                    {source.status === 'connected' ? (
                      <>
                        <span className="text-xs text-muted-foreground">
                          Last synced {source.last_sync_at ? new Date(source.last_sync_at).toLocaleDateString() : 'recently'}
                        </span>
                        <div className="flex items-center gap-1">
                          <Button variant="ghost" size="icon" className="h-8 w-8" onClick={() => handleConfigure(source)}>
                            <Settings2 className="h-3.5 w-3.5 text-muted-foreground" />
                          </Button>
                          <Button variant="outline" size="sm" className="h-8 text-xs" onClick={() => handleDelete(source)}>
                            Remove
                          </Button>
                        </div>
                      </>
                    ) : source.status === 'error' ? (
                      <>
                        <span className="text-xs text-red-500">{source.error_message || 'Connection timeout'}</span>
                        <Button variant="outline" size="sm" className="h-8 text-xs" onClick={() => handleRetry(source)} disabled={isConnecting}>
                          <RotateCcw className={cn('h-3.5 w-3.5 mr-1', isConnecting && 'animate-spin')} />
                          Retry
                        </Button>
                      </>
                    ) : (
                      <>
                        <span className="text-xs text-muted-foreground">Not connected</span>
                        <Button size="sm" className="h-8 text-xs" onClick={() => handleConnect(source)} disabled={isConnecting}>
                          {isConnecting ? (
                            <>
                              <RotateCcw className="h-3.5 w-3.5 animate-spin mr-1" />
                              Connecting...
                            </>
                          ) : (
                            'Connect'
                          )}
                        </Button>
                      </>
                    )}
                  </div>
                </CardContent>
              </Card>
            );
          })
        )}
        {filtered.length === 0 && sources.length > 0 && (
          <div className="col-span-full flex flex-col items-center justify-center py-20 text-center">
            <div className="flex h-16 w-16 items-center justify-center rounded-2xl bg-muted">
              <Search className="h-8 w-8 text-muted-foreground" />
            </div>
            <h3 className="mt-4 text-sm font-semibold">No sources match your search</h3>
            <p className="mt-1 text-sm text-muted-foreground">Try adjusting your search terms.</p>
          </div>
        )}
      </div>

      {/* Add Source Modal */}
      {showAddModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4">
          <div className="w-full max-w-md rounded-2xl bg-card p-6 shadow-xl animate-fade-in-up">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-lg font-semibold">Add Data Source</h2>
              <Button variant="ghost" size="icon" onClick={() => { setShowAddModal(false); setSelectedConnector(null); }}>
                <XCircle className="h-5 w-5" />
              </Button>
            </div>
            
            {!selectedConnector ? (
              <div className="space-y-3">
                <p className="text-sm text-muted-foreground">Select a connector to add</p>
                <div className="grid gap-2 max-h-80 overflow-y-auto">
                  {connectors.filter(c => c.status === 'available').map((connector) => (
                    <button
                      key={connector.id}
                      onClick={() => setSelectedConnector(connector)}
                      className="relative p-3 border rounded-lg text-left hover:border-primary/50 hover:bg-primary/5 transition-colors"
                    >
                      <div className="flex items-center gap-3">
                        <span className="text-2xl">{CONNECTOR_ICONS[connector.id] || '📦'}</span>
                        <div>
                          <div className="font-medium text-sm">{connector.name}</div>
                          <div className="text-xs text-muted-foreground">{connector.description}</div>
                          <div className="flex items-center gap-2 mt-1">
                            <Badge variant="secondary" className="text-[10px]">{connector.category}</Badge>
                            <Badge variant={connector.required_plan === 'starter' ? 'default' : connector.required_plan === 'professional' ? 'secondary' : 'outline'} className="text-[10px]">
                              {connector.required_plan}
                            </Badge>
                          </div>
                        </div>
                      </div>
                    </button>
                  ))}
                </div>
              </div>
            ) : (
              <form onSubmit={handleCreate} className="space-y-4">
                <div>
                  <label className="text-sm font-medium">Source Name</label>
                  <Input
                    defaultValue={selectedConnector.name}
                    placeholder="My Snowflake Warehouse"
                    className="mt-1"
                    required
                  />
                </div>
                <div className="text-sm text-muted-foreground">
                  Configuring <strong>{selectedConnector.name}</strong> ({selectedConnector.auth_type} authentication)
                </div>
                <div className="pt-4 border-t flex justify-end gap-2">
                  <Button type="button" variant="outline" onClick={() => setSelectedConnector(null)}>
                    Back
                  </Button>
                  <Button type="submit" disabled={createMutation.isPending}>
                    {createMutation.isPending ? 'Adding...' : 'Add Source'}
                  </Button>
                </div>
              </form>
            )}
          </div>
        </div>
      )}
    </div>
  );
}