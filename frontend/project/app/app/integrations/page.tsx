'use client';

import * as React from 'react';
import { Blocks, Search, Check, Plus, Settings2, Link2, XCircle } from 'lucide-react';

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
  useIntegrations,
  useConnectIntegration,
  useDisconnectIntegration,
} from '@/lib/api/hooks';
import type { Integration, IntegrationConfig } from '@/lib/api/types';
import { EmptyState } from '@/components/empty-state';
import { ErrorState } from '@/components/error-state';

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

const CATEGORIES = ['All', 'Warehouse', 'CRM', 'Analytics', 'ERP', 'BI'];

export default function IntegrationsPage() {
  const { toast } = useToast();
  
  const { data: integrations = [], isLoading, error, refetch } = useIntegrations();
  const connectMutation = useConnectIntegration();
  const disconnectMutation = useDisconnectIntegration();
  
  const [search, setSearch] = React.useState('');
  const [category, setCategory] = React.useState('All');
  const [connectingId, setConnectingId] = React.useState<string | null>(null);
  const [showConfigModal, setShowConfigModal] = React.useState<Integration | null>(null);

  const filtered = integrations.filter((int: Integration) => {
    const matchesSearch = int.name.toLowerCase().includes(search.toLowerCase()) ||
      int.description.toLowerCase().includes(search.toLowerCase());
    const matchesCategory = category === 'All' || int.category === category;
    return matchesSearch && matchesCategory;
  });

  const handleConnect = async (integration: Integration) => {
    setConnectingId(integration.id);
    try {
      await connectMutation.mutateAsync({
        connector_id: integration.id,
        config: {}, // In a real app, this would come from a config form
      });
      toast({ title: 'Connected', description: `${integration.name} is now connected` });
      refetch();
    } catch (error: any) {
      toast({ title: 'Connection failed', description: error.message, variant: 'destructive' });
    } finally {
      setConnectingId(null);
    }
  };

  const handleDisconnect = async (integration: Integration) => {
    if (!confirm(`Disconnect ${integration.name}? This will remove the integration.`)) return;
    
    try {
      await disconnectMutation.mutateAsync(integration.id);
      toast({ title: 'Disconnected', description: `${integration.name} has been disconnected` });
      refetch();
    } catch (error: any) {
      toast({ title: 'Disconnect failed', description: error.message, variant: 'destructive' });
    }
  };

  const handleConfigure = (integration: Integration) => {
    setShowConfigModal(integration);
  };

  if (isLoading && integrations.length === 0) {
    return (
      <div className="p-4 md:p-6 space-y-6">
        <div className="animate-pulse space-y-6">
          <div className="h-12 flex items-center gap-4">
            <div className="h-4 w-48 bg-muted rounded" />
            <div className="h-9 w-48 bg-muted rounded ml-auto" />
          </div>
          <div className="h-10 bg-muted rounded" />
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

  if (error && integrations.length === 0) {
    return (
      <ErrorState
        title="Failed to load integrations"
        message="Unable to fetch integrations from the server."
        onRetry={refetch}
      />
    );
  }

  return (
    <div className="p-4 md:p-6 space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <div className="flex items-center gap-2">
            <Blocks className="h-5 w-5 text-primary" />
            <h2 className="text-lg font-semibold">Integrations</h2>
          </div>
          <p className="mt-1 text-sm text-muted-foreground">
            Connect Lumina to your favorite tools
          </p>
        </div>
        <div className="relative">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
          <Input
            placeholder="Search..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="h-9 w-48 pl-9"
          />
        </div>
      </div>

      {/* Category filters */}
      <div className="flex flex-wrap gap-1.5">
        {CATEGORIES.map((cat, i) => (
          <button
            key={cat}
            onClick={() => setCategory(cat)}
            className={cn(
              'rounded-lg px-3 py-1.5 text-xs font-medium transition-colors',
              category === cat
                ? 'bg-primary text-primary-foreground'
                : 'border bg-background text-muted-foreground hover:text-foreground'
            )}
          >
            {cat}
          </button>
        ))}
      </div>

      {/* Grid */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {integrations.length === 0 ? (
          <div className="col-span-full flex flex-col items-center justify-center py-20 text-center">
            <div className="flex h-16 w-16 items-center justify-center rounded-2xl bg-muted">
              <Link2 className="h-8 w-8 text-muted-foreground" />
            </div>
            <h3 className="mt-4 text-sm font-semibold">No integrations yet</h3>
            <p className="mt-1 text-sm text-muted-foreground">Connect your first data source to start analyzing.</p>
            <Button className="mt-4" onClick={() => setShowConfigModal(null)}>
              Browse Connectors
            </Button>
          </div>
        ) : (
          filtered.map((int: Integration, i: number) => {
            const isConnecting = connectingId === int.id;
            const Icon = CONNECTOR_ICONS[int.id] || '📦';
            
            return (
              <Card
                key={int.id}
                className="group border bg-card transition-all hover:shadow-soft animate-fade-in-up"
                style={{ animationDelay: `${i * 40}ms` }}
              >
                <CardHeader>
                  <div className="flex items-start justify-between">
                    <div className="flex items-center gap-3">
                      <div className="flex h-11 w-11 items-center justify-center rounded-xl border bg-muted/50 text-2xl">
                        {Icon}
                      </div>
                      <div>
                        <CardTitle className="text-sm font-semibold">{int.name}</CardTitle>
                        <CardDescription className="text-xs">{int.category}</CardDescription>
                      </div>
                    </div>
                    {int.status === 'connected' && (
                      <Badge variant="secondary" className="gap-1 text-[10px] text-emerald-600 bg-emerald-500/10">
                        <Check className="h-2.5 w-2.5" />
                        Connected
                      </Badge>
                    )}
                  </div>
                </CardHeader>
                <CardContent>
                  <p className="text-sm text-muted-foreground">{int.description}</p>
                  <div className="mt-3 border-t pt-3">
                    {int.status === 'connected' ? (
                      <div className="flex gap-2">
                        <Button variant="outline" size="sm" className="flex-1 text-xs" onClick={() => handleConfigure(int)}>
                          <Settings2 className="h-3 w-3 mr-1" />
                          Configure
                        </Button>
                        <Button variant="outline" size="sm" className="h-8 text-xs" onClick={() => handleDisconnect(int)}>
                          <XCircle className="h-3 w-3 mr-1" />
                          Disconnect
                        </Button>
                      </div>
                    ) : (
                      <Button
                        size="sm"
                        className="w-full gap-1.5 text-xs"
                        onClick={() => handleConnect(int)}
                        disabled={isConnecting}
                      >
                        {isConnecting ? (
                          <>
                            <Blocks className="h-3.5 w-3.5 animate-spin" />
                            Connecting...
                          </>
                        ) : (
                          <>
                            <Plus className="h-3.5 w-3.5" />
                            Connect
                          </>
                        )}
                      </Button>
                    )}
                  </div>
                </CardContent>
              </Card>
            );
          }))}
        {filtered.length === 0 && integrations.length > 0 && (
          <div className="col-span-full flex flex-col items-center justify-center py-20 text-center">
            <div className="flex h-16 w-16 items-center justify-center rounded-2xl bg-muted">
              <Search className="h-8 w-8 text-muted-foreground" />
            </div>
            <h3 className="mt-4 text-sm font-semibold">No integrations match your search</h3>
            <p className="mt-1 text-sm text-muted-foreground">Try adjusting your search or filters.</p>
          </div>
        )}
      </div>

      {/* Connector Config Modal */}
      {showConfigModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4">
          <div className="w-full max-w-md rounded-2xl bg-card p-6 shadow-xl animate-fade-in-up">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-lg font-semibold">Add Integration</h2>
              <Button variant="ghost" size="icon" onClick={() => setShowConfigModal(null)}>
                <XCircle className="h-5 w-5" />
              </Button>
            </div>
            
            {!showConfigModal ? (
              <div className="space-y-3">
                <p className="text-sm text-muted-foreground">Select a connector to add</p>
                <div className="grid gap-2 max-h-80 overflow-y-auto">
                  {integrations.filter((i: Integration) => i.status !== 'connected').map((conn: Integration) => (
                    <button
                      key={conn.id}
                      onClick={() => setShowConfigModal(conn)}
                      className="relative p-3 border rounded-lg text-left hover:border-primary/50 hover:bg-primary/5 transition-colors"
                    >
                      <div className="flex items-center gap-3">
                        <span className="text-2xl">{CONNECTOR_ICONS[conn.id] || '📦'}</span>
                        <div>
                          <div className="font-medium text-sm">{conn.name}</div>
                          <div className="text-xs text-muted-foreground">{conn.description}</div>
                          <div className="flex items-center gap-2 mt-1">
                            <Badge variant="secondary" className="text-[10px]">{conn.category}</Badge>
                            <Badge variant={conn.required_plan === 'starter' ? 'default' : conn.required_plan === 'professional' ? 'secondary' : 'outline'} className="text-[10px]">
                              {conn.required_plan}
                            </Badge>
                          </div>
                        </div>
                      </div>
                    </button>
                  ))}
                </div>
              </div>
            ) : (
              <form onSubmit={(e) => { e.preventDefault(); if (showConfigModal) handleConnect(showConfigModal); }} className="space-y-4">
                <div>
                  <label className="text-sm font-medium">Integration Name</label>
                  <Input
                    defaultValue={showConfigModal.name}
                    placeholder="My Snowflake Warehouse"
                    className="mt-1"
                    required
                  />
                </div>
                <div className="text-sm text-muted-foreground">
                  Configuring <strong>{showConfigModal.name}</strong>
                </div>
                <div className="pt-4 border-t flex justify-end gap-2">
                  <Button type="button" variant="outline" onClick={() => setShowConfigModal(null)}>
                    Back
                  </Button>
                  <Button type="submit" disabled={connectingId === showConfigModal.id}>
                    {connectingId === showConfigModal.id ? 'Connecting...' : 'Connect'}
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