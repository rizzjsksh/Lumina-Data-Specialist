'use client';

import * as React from 'react';
import { Key, Plus, Copy, Trash2, Eye, EyeOff, AlertCircle, X } from 'lucide-react';

import { cn } from '@/lib/utils';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Input } from '@/components/ui/input';
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@/components/ui/card';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import { useToast } from '@/hooks/use-toast';
import {
  useApiKeys,
  useCreateApiKey,
  useDeleteApiKey,
} from '@/lib/api/hooks';
import type { ApiKey, ApiKeyCreate, ApiKeyCreateResponse } from '@/lib/api/types';
import { EmptyState } from '@/components/empty-state';
import { ErrorState } from '@/components/error-state';

export default function ApiKeysPage() {
  const { toast } = useToast();
  
  const { data: keys = [], isLoading, error, refetch } = useApiKeys();
  const createMutation = useCreateApiKey();
  const deleteMutation = useDeleteApiKey();
  
  const [showCreateModal, setShowCreateModal] = React.useState(false);
  const [newKeyName, setNewKeyName] = React.useState('');
  const [newKeyScopes, setNewKeyScopes] = React.useState<string[]>([]);
  const [newKeyExpiresIn, setNewKeyExpiresIn] = React.useState('365');
  const [showingRawKey, setShowingRawKey] = React.useState<string | null>(null);
  const [rawKeyValue, setRawKeyValue] = React.useState('');

  const availableScopes = ['read:data', 'write:data', 'read:reports', 'write:reports', 'admin:org', 'admin:users'];

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newKeyName.trim()) return;
    
    try {
      const response = await createMutation.mutateAsync({
        name: newKeyName,
        scopes: newKeyScopes,
        expires_in_days: newKeyExpiresIn === '0' ? undefined : Number(newKeyExpiresIn),
      });
      
      setRawKeyValue(response.raw_key);
      setShowingRawKey(response.api_key.id);
      setShowCreateModal(false);
      setNewKeyName('');
      setNewKeyScopes([]);
      setNewKeyExpiresIn('365');
      refetch();
    } catch (error: any) {
      toast({ title: 'Failed to create key', description: error.message, variant: 'destructive' });
    }
  };

  const handleDelete = async (key: ApiKey) => {
    if (!confirm(`Delete ${key.name}? This action cannot be undone and the key will stop working immediately.`)) return;
    
    try {
      await deleteMutation.mutateAsync(key.id);
      toast({ title: 'Key deleted', description: `${key.name} has been removed` });
      refetch();
    } catch (error: any) {
      toast({ title: 'Delete failed', description: error.message, variant: 'destructive' });
    }
  };

  const copyToClipboard = async (value: string) => {
    await navigator.clipboard.writeText(value);
    toast({ title: 'Copied', description: 'API key copied to clipboard' });
  };

  if (isLoading && keys.length === 0) {
    return (
      <div className="p-4 md:p-6 space-y-6">
        <div className="animate-pulse space-y-6">
          <div className="h-12 flex items-center gap-4">
            <div className="h-4 w-48 bg-muted rounded" />
            <div className="h-9 w-48 bg-muted rounded ml-auto" />
          </div>
          <div className="space-y-4">
            {Array.from({ length: 3 }).map((_, i) => (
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

  if (error && keys.length === 0) {
    return (
      <ErrorState
        title="Failed to load API keys"
        message="Unable to fetch API keys from the server."
        onRetry={refetch}
      />
    );
  }

  return (
    <div className="p-4 md:p-6 space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <div className="flex items-center gap-2">
            <Key className="h-5 w-5 text-primary" />
            <h2 className="text-lg font-semibold">API Keys</h2>
          </div>
          <p className="mt-1 text-sm text-muted-foreground">
            Manage API access tokens for programmatic access
          </p>
        </div>
        <Button size="sm" className="gap-1.5" onClick={() => setShowCreateModal(true)}>
          <Plus className="h-3.5 w-3.5" />
          Generate Key
        </Button>
      </div>

      {/* Keys list */}
      <div className="space-y-4">
        {keys.length === 0 ? (
          <EmptyState
            icon={Key}
            title="No API keys yet"
            description="Generate your first API key to start integrating Lumina with your applications."
            action={{ label: 'Generate Key', onClick: () => setShowCreateModal(true) }}
          />
        ) : (
          keys.map((key: ApiKey) => (
            <Card
              key={key.id}
              className="border bg-card animate-fade-in-up"
            >
              <CardHeader>
                <div className="flex items-start justify-between">
                  <div>
                    <CardTitle className="text-sm font-semibold">{key.name}</CardTitle>
                    <CardDescription className="text-xs mt-1">
                      Created {key.created_at ? new Date(key.created_at).toLocaleDateString() : 'Recently'} 
                      · Last used {key.last_used_at ? new Date(key.last_used_at).toLocaleDateString() : 'Never'}
                    </CardDescription>
                  </div>
                  <Badge variant="secondary" className={cn('text-xs', key.expires_at && new Date(key.expires_at) < new Date() ? 'bg-red-500/10 text-red-600' : 'bg-emerald-500/10 text-emerald-600')}>
                    {key.expires_at && new Date(key.expires_at) < new Date() ? 'Expired' : 'Active'}
                  </Badge>
                </div>
              </CardHeader>
              <CardContent>
                <div className="flex items-center gap-2 rounded-lg border bg-muted/30 p-3">
                  <code className="flex-1 font-mono text-sm">
                    {showingRawKey === key.id ? rawKeyValue : `${key.key_preview}••••••••`}
                  </code>
                  <Button
                    variant="ghost"
                    size="icon"
                    className="h-8 w-8"
                    onClick={() => {
                      if (showingRawKey === key.id) {
                        setShowingRawKey(null);
                      } else {
                        // In a real app, you'd fetch the full key or it would only be shown once
                        toast({ title: 'Key hidden', description: 'Full key only shown once on creation' });
                      }
                    }}
                  >
                    {showingRawKey === key.id ? <EyeOff className="h-3.5 w-3.5 text-muted-foreground" /> : <Eye className="h-3.5 w-3.5 text-muted-foreground" />}
                  </Button>
                  <Button
                    variant="ghost"
                    size="icon"
                    className="h-8 w-8"
                    onClick={() => copyToClipboard(showingRawKey === key.id ? rawKeyValue : key.key_preview + '••••••••')}
                  >
                    <Copy className="h-3.5 w-3.5 text-muted-foreground" />
                  </Button>
                  <Button
                    variant="ghost"
                    size="icon"
                    className="h-8 w-8"
                    onClick={() => handleDelete(key)}
                    disabled={deleteMutation.isPending}
                  >
                    <Trash2 className="h-3.5 w-3.5 text-muted-foreground hover:text-red-500" />
                  </Button>
                </div>
                <div className="mt-2 flex flex-wrap gap-1.5">
                  {key.scopes.map((scope) => (
                    <Badge key={scope} variant="secondary" className="text-[10px]">{scope}</Badge>
                  ))}
                </div>
              </CardContent>
            </Card>
        )))}
      </div>

      {/* Create Key Modal */}
      {showCreateModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4">
          <div className="w-full max-w-md rounded-2xl bg-card p-6 shadow-xl animate-fade-in-up">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-lg font-semibold">Generate API Key</h2>
              <Button variant="ghost" size="icon" onClick={() => setShowCreateModal(false)}>
                <X className="h-5 w-5" />
              </Button>
            </div>
            <form onSubmit={handleCreate} className="space-y-4">
              <div>
                <label className="text-sm font-medium">Key Name</label>
                <Input
                  placeholder="Production Dashboard"
                  value={newKeyName}
                  onChange={(e) => setNewKeyName(e.target.value)}
                  className="mt-1"
                  required
                />
              </div>
              <div>
                <label className="text-sm font-medium">Scopes</label>
                <div className="mt-1 flex flex-wrap gap-2">
                  {availableScopes.map((scope) => (
                    <label
                      key={scope}
                      className={cn(
                        'inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-xs cursor-pointer transition-colors',
                        newKeyScopes.includes(scope)
                          ? 'border-primary bg-primary/10 text-primary'
                          : 'border-muted-foreground/20 text-muted-foreground hover:border-primary/50'
                      )}
                    >
                      <input
                        type="checkbox"
                        checked={newKeyScopes.includes(scope)}
                        onChange={(e) => {
                          if (e.target.checked) {
                            setNewKeyScopes([...newKeyScopes, scope]);
                          } else {
                            setNewKeyScopes(newKeyScopes.filter((s) => s !== scope));
                          }
                        }}
                        className="sr-only"
                      />
                      {scope}
                    </label>
                  ))}
                </div>
              </div>
              <div>
                <label className="text-sm font-medium">Expiration</label>
                <Select value={newKeyExpiresIn} onValueChange={setNewKeyExpiresIn}>
                  <SelectTrigger className="mt-1">
                    <SelectValue placeholder="Select expiration" />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="30">30 days</SelectItem>
                    <SelectItem value="90">90 days</SelectItem>
                    <SelectItem value="365">1 year</SelectItem>
                    <SelectItem value="730">2 years</SelectItem>
                    <SelectItem value="0">Never expires</SelectItem>
                  </SelectContent>
                </Select>
              </div>
              <div className="pt-4 border-t flex justify-end gap-2">
                <Button type="button" variant="outline" onClick={() => setShowCreateModal(false)}>
                  Cancel
                </Button>
                <Button type="submit" disabled={createMutation.isPending}>
                  {createMutation.isPending ? 'Generating...' : 'Generate Key'}
                </Button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Raw Key Display Modal */}
      {showingRawKey && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4">
          <div className="w-full max-w-md rounded-2xl bg-card p-6 shadow-xl animate-fade-in-up border-2 border-amber-500/50">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-lg font-semibold">API Key Created</h2>
            </div>
            <div className="space-y-3">
              <div className="rounded-lg bg-amber-500/10 border border-amber-500/20 p-4">
                <div className="flex items-center gap-2 text-xs text-amber-700 mb-2">
                  <AlertCircle className="h-3.5 w-3.5" />
                  <span className="font-medium">Save this key now. It will not be shown again.</span>
                </div>
                <div className="flex gap-2">
                  <code className="flex-1 font-mono text-sm bg-background p-2 rounded border">{rawKeyValue}</code>
                  <Button size="icon" onClick={() => copyToClipboard(rawKeyValue)}>
                    <Copy className="h-3.5 w-3.5" />
                  </Button>
                </div>
              </div>
              <p className="text-xs text-muted-foreground text-center">
                Copy this key and store it securely. You will not be able to view it again.
              </p>
            </div>
            <Button className="mt-4 w-full" onClick={() => { setShowingRawKey(null); setRawKeyValue(''); }}>
              I've saved the key
            </Button>
          </div>
        </div>
      )}
    </div>
  );
}