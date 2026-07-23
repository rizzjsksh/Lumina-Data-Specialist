'use client';

import * as React from 'react';
import {
  User,
  Building2,
  Bell,
  Palette,
  CreditCard,
  Key,
  Shield,
  Check,
  Copy,
  Plus,
  Trash2,
  Sun,
  Moon,
  Monitor,
  Mail,
  AlertTriangle,
  FileText,
  Users,
  X,
  AlertCircle,
  Eye,
  EyeOff,
} from 'lucide-react';

import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';

import { cn } from '@/lib/utils';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Textarea } from '@/components/ui/textarea';
import { Badge } from '@/components/ui/badge';
import { Switch } from '@/components/ui/switch';
import { Avatar, AvatarFallback, AvatarImage } from '@/components/ui/avatar';
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@/components/ui/card';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { useTheme } from 'next-themes';
import { useToast } from '@/hooks/use-toast';
import {
  useUserProfile,
  useUpdateUserProfile,
  useWorkspaceSettings,
  useUpdateWorkspaceSettings,
  useNotificationSettings,
  useUpdateNotificationSettings,
  useSecuritySettings,
  useUpdateSecuritySettings,
  useApiKeys,
  useCreateApiKey,
  useDeleteApiKey,
  useBillingSettings,
} from '@/lib/api/hooks';
import type { UserProfile, WorkspaceSettings, NotificationSettings, SecuritySettings, ApiKey, ApiKeyCreate, ApiKeyCreateResponse } from '@/lib/api/types';
import { EmptyState } from '@/components/empty-state';
import { ErrorState } from '@/components/error-state';

const tabs = [
  { value: 'profile', label: 'Profile', icon: User },
  { value: 'workspace', label: 'Workspace', icon: Building2 },
  { value: 'notifications', label: 'Notifications', icon: Bell },
  { value: 'theme', label: 'Theme', icon: Palette },
  { value: 'billing', label: 'Billing', icon: CreditCard },
  { value: 'api-keys', label: 'API Keys', icon: Key },
  { value: 'security', label: 'Security', icon: Shield },
];

export default function SettingsPage() {
  const { theme, setTheme } = useTheme();

  return (
    <div className="p-4 md:p-6">
      <Tabs defaultValue="profile" className="w-full">
        <div className="flex flex-col lg:flex-row gap-6">
          {/* Sidebar tabs */}
          <div className="lg:w-56 shrink-0">
            <TabsList className="flex h-auto w-full flex-col items-stretch gap-1 bg-transparent p-0">
              {tabs.map((tab) => (
                <TabsTrigger
                  key={tab.value}
                  value={tab.value}
                  className="justify-start gap-2 rounded-lg px-3 py-2 text-sm data-[state=active]:bg-muted"
                >
                  <tab.icon className="h-4 w-4" />
                  {tab.label}
                </TabsTrigger>
              ))}
            </TabsList>
          </div>

          {/* Content */}
          <div className="flex-1 min-w-0">
            <TabsContent value="profile" className="mt-0">
              <ProfileSettings />
            </TabsContent>
            <TabsContent value="workspace" className="mt-0">
              <WorkspaceSettings />
            </TabsContent>
            <TabsContent value="notifications" className="mt-0">
              <NotificationSettings />
            </TabsContent>
            <TabsContent value="theme" className="mt-0">
              <ThemeSettings currentTheme={theme} setTheme={setTheme} />
            </TabsContent>
            <TabsContent value="billing" className="mt-0">
              <BillingSettings />
            </TabsContent>
            <TabsContent value="api-keys" className="mt-0">
              <ApiKeysSettings />
            </TabsContent>
            <TabsContent value="security" className="mt-0">
              <SecuritySettings />
            </TabsContent>
          </div>
        </div>
      </Tabs>
    </div>
  );
}

function Section({ title, description, children }: { title: string; description: string; children: React.ReactNode }) {
  return (
    <Card className="border bg-card">
      <CardHeader>
        <CardTitle className="text-base">{title}</CardTitle>
        <CardDescription className="text-sm">{description}</CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">{children}</CardContent>
    </Card>
  );
}

function ProfileSettings() {
  const { toast } = useToast();
  const { data: profile, isLoading, error, refetch } = useUserProfile();
  const updateMutation = useUpdateUserProfile();
  
  const [avatarPreview, setAvatarPreview] = React.useState<string | null>(null);
  const [formData, setFormData] = React.useState({
    first_name: '',
    last_name: '',
    email: '',
    bio: '',
  });

  React.useEffect(() => {
    if (profile) {
      setFormData({
        first_name: profile.first_name || '',
        last_name: profile.last_name || '',
        email: profile.email || '',
        bio: profile.bio || '',
      });
    }
  }, [profile]);

  const handleChange = (e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement>) => {
    setFormData(prev => ({ ...prev, [e.target.name]: e.target.value }));
  };

  const handleAvatarChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) {
      const reader = new FileReader();
      reader.onloadend = () => {
        setAvatarPreview(reader.result as string);
      };
      reader.readAsDataURL(file);
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await updateMutation.mutateAsync(formData);
      toast({ title: 'Profile updated', description: 'Your changes have been saved' });
      refetch();
    } catch (error: any) {
      toast({ title: 'Update failed', description: error.message, variant: 'destructive' });
    }
  };

  if (isLoading && !profile) {
    return <div className="animate-pulse space-y-6 max-w-2xl">...</div>;
  }

  if (error && !profile) {
    return <ErrorState title="Failed to load profile" message="Unable to fetch profile from the server." onRetry={refetch} />;
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-6 max-w-2xl">
      <Section title="Profile" description="Update your personal information and avatar.">
        <div className="flex items-center gap-4">
          <Avatar className="h-16 w-16">
            <AvatarImage src={avatarPreview || profile?.avatar_url} />
            <AvatarFallback>{formData.first_name?.[0] || ''}{formData.last_name?.[0] || ''}</AvatarFallback>
          </Avatar>
          <div>
            <Button variant="outline" size="sm" type="button" onClick={() => document.getElementById('avatar-upload')?.click()}>
              Change avatar
            </Button>
            <input id="avatar-upload" type="file" accept="image/*" onChange={handleAvatarChange} className="hidden" />
            <p className="mt-1 text-xs text-muted-foreground">JPG, PNG or GIF. Max 2MB.</p>
          </div>
        </div>
        <div className="grid gap-4 sm:grid-cols-2">
          <div className="space-y-2">
            <Label htmlFor="first_name">First name</Label>
            <Input id="first_name" name="first_name" value={formData.first_name} onChange={handleChange} />
          </div>
          <div className="space-y-2">
            <Label htmlFor="last_name">Last name</Label>
            <Input id="last_name" name="last_name" value={formData.last_name} onChange={handleChange} />
          </div>
        </div>
        <div className="space-y-2">
          <Label htmlFor="email">Email</Label>
          <Input id="email" name="email" type="email" value={formData.email} onChange={handleChange} />
        </div>
        <div className="space-y-2">
          <Label htmlFor="bio">Bio</Label>
          <Textarea id="bio" name="bio" rows={3} value={formData.bio} onChange={handleChange} />
        </div>
        <div className="flex justify-end gap-2">
          <Button type="button" variant="outline" onClick={() => { setFormData(profile ? { first_name: profile.first_name, last_name: profile.last_name, email: profile.email, bio: profile.bio } : { first_name: '', last_name: '', email: '', bio: '' }); setAvatarPreview(null); }}>
            Cancel
          </Button>
          <Button type="submit" disabled={updateMutation.isPending}>
            {updateMutation.isPending ? 'Saving...' : 'Save changes'}
          </Button>
        </div>
      </Section>
    </form>
  );
}

function WorkspaceSettings() {
  const { toast } = useToast();
  const { data: settings, isLoading, error, refetch } = useWorkspaceSettings();
  const updateMutation = useUpdateWorkspaceSettings();
  
  const [formData, setFormData] = React.useState({
    name: '',
    slug: '',
    timezone: '',
    allow_member_invites: false,
  });

  React.useEffect(() => {
    if (settings) {
      setFormData({
        name: settings.name || '',
        slug: settings.slug || '',
        timezone: settings.timezone || 'America/New_York',
        allow_member_invites: settings.allow_member_invites || false,
      });
    }
  }, [settings]);

  const handleChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const target = e.target as HTMLInputElement;
    setFormData(prev => ({ ...prev, [target.name]: target.type === 'checkbox' ? target.checked : target.value }));
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await updateMutation.mutateAsync(formData);
      toast({ title: 'Settings updated', description: 'Workspace settings have been saved' });
      refetch();
    } catch (error: any) {
      toast({ title: 'Update failed', description: error.message, variant: 'destructive' });
    }
  };

  if (isLoading && !settings) return <div className="animate-pulse space-y-6 max-w-2xl">...</div>;
  if (error && !settings) return <ErrorState title="Failed to load settings" message="Unable to fetch workspace settings from the server." onRetry={refetch} />;

  return (
    <form onSubmit={handleSubmit} className="space-y-6 max-w-2xl">
      <Section title="Workspace" description="Manage your workspace name, plan, and settings.">
        <div className="space-y-2">
          <Label htmlFor="name">Workspace name</Label>
          <Input id="name" name="name" value={formData.name} onChange={handleChange} />
        </div>
        <div className="space-y-2">
          <Label htmlFor="slug">Workspace URL</Label>
          <div className="flex items-center gap-2">
            <span className="text-sm text-muted-foreground">lumina.ai/</span>
            <Input id="slug" name="slug" value={formData.slug} onChange={handleChange} className="flex-1" />
          </div>
        </div>
        <div className="space-y-2">
          <Label htmlFor="timezone">Default timezone</Label>
          <Input id="timezone" name="timezone" value={formData.timezone} onChange={handleChange} />
        </div>
        <div className="flex items-center justify-between rounded-lg border p-3">
          <div>
            <div className="text-sm font-medium">Allow team members to invite others</div>
            <div className="text-xs text-muted-foreground">Let editors invite new members to the workspace</div>
          </div>
          <Switch
            id="allow_member_invites"
            name="allow_member_invites"
            checked={formData.allow_member_invites}
            onChange={(e) => setFormData(prev => ({ ...prev, allow_member_invites: e.target.checked }))}
          />
        </div>
        <div className="flex justify-end gap-2">
          <Button type="button" variant="outline" onClick={() => { setFormData(settings ? { name: settings.name, slug: settings.slug, timezone: settings.timezone, allow_member_invites: settings.allow_member_invites } : { name: '', slug: '', timezone: 'America/New_York', allow_member_invites: false }); }}>
            Cancel
          </Button>
          <Button type="submit" disabled={updateMutation.isPending}>
            {updateMutation.isPending ? 'Saving...' : 'Save changes'}
          </Button>
        </div>
      </Section>
    </form>
  );
}

function NotificationSettings() {
  const { toast } = useToast();
  const { data: settings, isLoading, error, refetch } = useNotificationSettings();
  const updateMutation = useUpdateNotificationSettings();
  
  const [formData, setFormData] = React.useState({
    email_enabled: true,
    push_enabled: true,
    slack_enabled: false,
    webhook_enabled: false,
    preferences: {},
  });

  React.useEffect(() => {
    if (settings) {
      setFormData({
        email_enabled: settings.email_enabled,
        push_enabled: settings.push_enabled,
        slack_enabled: settings.slack_enabled,
        webhook_enabled: settings.webhook_enabled,
        preferences: settings.preferences || {},
      });
    }
  }, [settings]);

  const handleChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const { name, checked } = e.target;
    setFormData(prev => ({ ...prev, [name]: checked }));
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await updateMutation.mutateAsync(formData);
      toast({ title: 'Settings updated', description: 'Notification preferences have been saved' });
      refetch();
    } catch (error: any) {
      toast({ title: 'Update failed', description: error.message, variant: 'destructive' });
    }
  };

  const items = [
    { name: 'email_enabled', label: 'Email notifications', description: 'Receive emails about reports and insights', icon: Mail },
    { name: 'push_enabled', label: 'Anomaly alerts', description: 'Get notified when anomalies are detected', icon: AlertTriangle },
    { name: 'slack_enabled', label: 'Report ready', description: 'Notify when a scheduled report is generated', icon: FileText },
    { name: 'webhook_enabled', label: 'Team mentions', description: 'Get notified when team members mention you', icon: Users },
  ];

  if (isLoading && !settings) return <div className="animate-pulse space-y-6 max-w-2xl">...</div>;
  if (error && !settings) return <ErrorState title="Failed to load settings" message="Unable to fetch notification settings from the server." onRetry={refetch} />;

  return (
    <form onSubmit={handleSubmit} className="space-y-6 max-w-2xl">
      <Section title="Notifications" description="Choose what you want to be notified about.">
        {items.map((item) => (
          <div key={item.name} className="flex items-center justify-between rounded-lg border p-3">
            <div className="flex items-center gap-3">
              <item.icon className="h-4 w-4 text-muted-foreground" />
              <div>
                <div className="text-sm font-medium">{item.label}</div>
                <div className="text-xs text-muted-foreground">{item.description}</div>
              </div>
            </div>
            <Switch
              id={item.name}
              name={item.name}
              checked={formData[item.name as keyof typeof formData]}
              onChange={(e) => setFormData(prev => ({ ...prev, [item.name]: e.target.checked }))}
            />
          </div>
        ))}
      </Section>
    </form>
  );
}

function ThemeSettings({ currentTheme, setTheme }: { currentTheme?: string; setTheme: (t: string) => void }) {
  const options = [
    { value: 'light', label: 'Light', icon: Sun },
    { value: 'dark', label: 'Dark', icon: Moon },
    { value: 'system', label: 'System', icon: Monitor },
  ];

  return (
    <div className="space-y-6 max-w-2xl">
      <Section title="Theme" description="Choose your preferred color scheme.">
        <div className="grid grid-cols-3 gap-3">
          {options.map((opt) => (
            <button
              key={opt.value}
              onClick={() => setTheme(opt.value)}
              className={cn(
                'flex flex-col items-center gap-2 rounded-xl border-2 p-4 transition-all',
                currentTheme === opt.value
                  ? 'border-primary bg-primary/5'
                  : 'border-border hover:border-primary/30'
              )}
            >
              <opt.icon className="h-5 w-5" />
              <span className="text-sm font-medium">{opt.label}</span>
              {currentTheme === opt.value && <Check className="h-3 w-3 text-primary" />}
            </button>
          ))}
        </div>
      </Section>
    </div>
  );
}

function BillingSettings() {
  const { toast } = useToast();
  const { data: settings, isLoading, error, refetch } = useBillingSettings();
  
  if (isLoading && !settings) return <div className="animate-pulse space-y-6 max-w-2xl">...</div>;
  if (error && !settings) return <ErrorState title="Failed to load billing" message="Unable to fetch billing settings from the server." onRetry={refetch} />;

  return (
    <div className="space-y-6 max-w-2xl">
      <Section title="Current Plan" description="You are currently on the Growth plan.">
        <div className="flex items-center justify-between rounded-xl border bg-muted/30 p-4">
          <div>
            <div className="flex items-center gap-2">
              <span className="text-lg font-bold">{settings?.plan || 'Growth'}</span>
              <Badge variant="secondary" className="text-xs">Current</Badge>
            </div>
            <p className="mt-1 text-sm text-muted-foreground">{settings?.renewal ? `Renews ${settings.renewal}` : 'Renews Nov 1, 2024'}</p>
          </div>
          <Button variant="outline" size="sm">Change plan</Button>
        </div>
        <div className="grid grid-cols-2 gap-4">
          <div className="rounded-lg border p-3">
            <div className="text-xs text-muted-foreground">AI Queries</div>
            <div className="mt-1 text-sm font-medium">{settings?.usage?.ai_queries || 'Unlimited'}</div>
          </div>
          <div className="rounded-lg border p-3">
            <div className="text-xs text-muted-foreground">Storage Used</div>
            <div className="mt-1 text-sm font-medium">{settings?.usage?.storage || '6.8 GB / 10 GB'}</div>
          </div>
        </div>
      </Section>
      <Section title="Payment Method" description="Manage your billing details.">
        <div className="flex items-center justify-between rounded-lg border p-3">
          <div className="flex items-center gap-3">
            <div className="flex h-8 w-12 items-center justify-center rounded bg-muted text-xs font-bold">VISA</div>
            <span className="text-sm">{settings?.payment_method || '•••• 4242'}</span>
          </div>
          <Button variant="outline" size="sm">Update</Button>
        </div>
      </Section>
    </div>
  );
}

function ApiKeysSettings() {
  const { toast } = useToast();
  const { data: keys = [], isLoading, error, refetch } = useApiKeys();
  const createMutation = useCreateApiKey();
  const deleteMutation = useDeleteApiKey();
  
  const [showCreateModal, setShowCreateModal] = React.useState(false);
  const [newKeyName, setNewKeyName] = React.useState('');
  const [newKeyScopes, setNewKeyScopes] = React.useState<string[]>([]);
  const [newKeyExpiresIn, setNewKeyExpiresIn] = React.useState(365);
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
        expires_in_days: newKeyExpiresIn,
      });
      
      setRawKeyValue(response.raw_key);
      setShowingRawKey(response.api_key.id);
      setShowCreateModal(false);
      setNewKeyName('');
      setNewKeyScopes([]);
      setNewKeyExpiresIn(365);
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

  if (isLoading && keys.length === 0) return <div className="animate-pulse space-y-6 max-w-2xl">...</div>;
  if (error && keys.length === 0) return <ErrorState title="Failed to load API keys" message="Unable to fetch API keys from the server." onRetry={refetch} />;

  return (
    <div className="space-y-6 max-w-2xl">
      <Section title="API Keys" description="Manage your API access tokens for programmatic access.">
        <div className="space-y-4">
          {keys.length === 0 ? (
            <EmptyState
              icon={Key}
              title="No API keys yet"
              description="Generate your first API key to start integrating Lumina with your applications."
              action={{ label: 'Generate Key', onClick: () => setShowCreateModal(true) }}
            />
          ) : (
            keys.map((key) => (
              <Card key={key.id} className="border bg-card animate-fade-in-up">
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
            ))
          )}
        </div>
      </Section>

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
                    <SelectItem value={30}>30 days</SelectItem>
                    <SelectItem value={90}>90 days</SelectItem>
                    <SelectItem value={365}>1 year</SelectItem>
                    <SelectItem value={730}>2 years</SelectItem>
                    <SelectItem value={0}>Never expires</SelectItem>
                  </SelectContent>
                </Select>
              </div>
              <div className="pt-4 border-t flex justify-end gap-2">
                <Button type="button" variant="outline" onClick={() => { setShowCreateModal(false); setNewKeyName(''); setNewKeyScopes([]); setNewKeyExpiresIn(365); }}>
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

function SecuritySettings() {
  const { toast } = useToast();
  const { data: settings, isLoading, error, refetch } = useSecuritySettings();
  const updateMutation = useUpdateSecuritySettings();
  
  const [formData, setFormData] = React.useState({
    require_mfa: false,
    session_timeout_minutes: 60,
    password_min_length: 8,
    password_require_special: true,
    allowed_ip_ranges: [],
    sso_enabled: false,
    sso_provider: '',
    sso_config: {},
  });

  React.useEffect(() => {
    if (settings) {
      setFormData({
        require_mfa: settings.require_mfa,
        session_timeout_minutes: settings.session_timeout_minutes,
        password_min_length: settings.password_min_length,
        password_require_special: settings.password_require_special,
        allowed_ip_ranges: settings.allowed_ip_ranges || [],
        sso_enabled: settings.sso_enabled,
        sso_provider: settings.sso_provider || '',
        sso_config: settings.sso_config || {},
      });
    }
  }, [settings]);

  const handleChange = (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) => {
    const target = e.target as HTMLInputElement;
    const { name, value, type, checked } = target;
    setFormData(prev => ({ ...prev, [name]: type === 'checkbox' ? checked : value }));
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await updateMutation.mutateAsync(formData);
      toast({ title: 'Settings updated', description: 'Security settings have been saved' });
      refetch();
    } catch (error: any) {
      toast({ title: 'Update failed', description: error.message, variant: 'destructive' });
    }
  };

  if (isLoading && !settings) return <div className="animate-pulse space-y-6 max-w-2xl">...</div>;
  if (error && !settings) return <ErrorState title="Failed to load settings" message="Unable to fetch security settings from the server." onRetry={refetch} />;

  return (
    <form onSubmit={handleSubmit} className="space-y-6 max-w-2xl">
      <Section title="Password" description="Update your password to keep your account secure.">
        <div className="space-y-2">
          <Label htmlFor="current_password">Current password</Label>
          <Input id="current_password" type="password" placeholder="••••••••" />
        </div>
        <div className="grid gap-4 sm:grid-cols-2">
          <div className="space-y-2">
            <Label htmlFor="new_password">New password</Label>
            <Input id="new_password" type="password" placeholder="••••••••" />
          </div>
          <div className="space-y-2">
            <Label htmlFor="confirm_password">Confirm new password</Label>
            <Input id="confirm_password" type="password" placeholder="••••••••" />
          </div>
        </div>
        <div className="flex justify-end">
          <Button type="submit" disabled={updateMutation.isPending}>
            {updateMutation.isPending ? 'Updating...' : 'Update password'}
          </Button>
        </div>
      </Section>
      <Section title="Two-Factor Authentication" description="Add an extra layer of security to your account.">
        <div className="flex items-center justify-between rounded-lg border p-3">
          <div>
            <div className="text-sm font-medium">Authenticator app</div>
            <div className="text-xs text-muted-foreground">Use Google Authenticator or similar</div>
          </div>
          <Switch />
        </div>
      </Section>
      <Section title="Active Sessions" description="Manage devices logged into your account.">
        <div className="space-y-2">
          {[
            { device: 'MacBook Pro · Chrome', location: 'San Francisco, CA', current: true },
            { device: 'iPhone 15 · Safari', location: 'San Francisco, CA', current: false },
          ].map((session) => (
            <div key={session.device} className="flex items-center justify-between rounded-lg border p-3">
              <div>
                <div className="flex items-center gap-2 text-sm font-medium">
                  {session.device}
                  {session.current && <Badge variant="secondary" className="text-xs">Current</Badge>}
                </div>
                <div className="text-xs text-muted-foreground">{session.location}</div>
              </div>
              {!session.current && (
                <Button variant="ghost" size="sm" className="text-red-500 hover:text-red-600">
                  Revoke
                </Button>
              )}
            </div>
          ))}
        </div>
      </Section>
    </form>
  );
}