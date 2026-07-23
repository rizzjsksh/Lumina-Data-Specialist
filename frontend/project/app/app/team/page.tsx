'use client';

import * as React from 'react';
import { Users, Plus, MoreHorizontal, Mail, Shield, UserCheck, UserX, Edit2, Trash2 } from 'lucide-react';

import { cn } from '@/lib/utils';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Input } from '@/components/ui/input';
import { Avatar, AvatarFallback, AvatarImage } from '@/components/ui/avatar';
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import { useToast } from '@/hooks/use-toast';
import {
  useTeamMembers,
  useInviteTeamMember,
  useUpdateTeamMember,
  useRemoveTeamMember,
} from '@/lib/api/hooks';
import type { TeamMember, TeamInvite, TeamMemberUpdate } from '@/lib/api/types';
import { EmptyState } from '@/components/empty-state';
import { ErrorState } from '@/components/error-state';

export default function TeamPage() {
  const { toast } = useToast();
  
  const { data: members = [], isLoading, error, refetch } = useTeamMembers();
  const inviteMutation = useInviteTeamMember();
  const updateMutation = useUpdateTeamMember();
  const removeMutation = useRemoveTeamMember();
  
  const [showInviteModal, setShowInviteModal] = React.useState(false);
  const [inviteEmail, setInviteEmail] = React.useState('');
  const [inviteRole, setInviteRole] = React.useState<'admin' | 'editor' | 'viewer'>('viewer');
  const [editingId, setEditingId] = React.useState<string | null>(null);
  const [editingRole, setEditingRole] = React.useState<'admin' | 'editor' | 'viewer'>('viewer');

  const stats = {
    total: members.length,
    active: members.filter((m) => m.status === 'active').length,
    invited: members.filter((m) => m.status === 'invited').length,
  };

  const handleInvite = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!inviteEmail.trim()) return;
    
    try {
      await inviteMutation.mutateAsync({ email: inviteEmail, role: inviteRole });
      toast({ title: 'Invitation sent', description: `An invite has been sent to ${inviteEmail}` });
      setInviteEmail('');
      setShowInviteModal(false);
      refetch();
    } catch (error: any) {
      toast({ title: 'Invite failed', description: error.message, variant: 'destructive' });
    }
  };

  const handleRoleChange = async (member: TeamMember, role: 'admin' | 'editor' | 'viewer') => {
    try {
      await updateMutation.mutateAsync({ id: member.id, data: { role } });
      toast({ title: 'Role updated', description: `${member.full_name} is now a ${role}` });
      refetch();
    } catch (error: any) {
      toast({ title: 'Update failed', description: error.message, variant: 'destructive' });
    }
  };

  const handleStatusChange = async (member: TeamMember, status: 'active' | 'suspended') => {
    try {
      await updateMutation.mutateAsync({ id: member.id, data: { status } });
      toast({ title: 'Status updated', description: `${member.full_name} is now ${status}` });
      refetch();
    } catch (error: any) {
      toast({ title: 'Update failed', description: error.message, variant: 'destructive' });
    }
  };

  const handleRemove = async (member: TeamMember) => {
    if (!confirm(`Remove ${member.full_name}? This action cannot be undone.`)) return;
    
    try {
      await removeMutation.mutateAsync(member.id);
      toast({ title: 'Member removed', description: `${member.full_name} has been removed` });
      refetch();
    } catch (error: any) {
      toast({ title: 'Remove failed', description: error.message, variant: 'destructive' });
    }
  };

  const handleStartEdit = (member: TeamMember) => {
    setEditingId(member.id);
    setEditingRole(member.role);
  };

  const handleSaveEdit = async (member: TeamMember) => {
    try {
      await updateMutation.mutateAsync({ id: member.id, data: { role: editingRole } });
      toast({ title: 'Role updated', description: `${member.full_name} is now a ${editingRole}` });
      setEditingId(null);
      refetch();
    } catch (error: any) {
      toast({ title: 'Update failed', description: error.message, variant: 'destructive' });
    }
  };

  if (isLoading && members.length === 0) {
    return (
      <div className="p-4 md:p-6 space-y-6">
        <div className="animate-pulse space-y-6">
          <div className="h-12 flex items-center gap-4">
            <div className="h-4 w-48 bg-muted rounded" />
            <div className="h-9 w-48 bg-muted rounded ml-auto" />
          </div>
          <div className="grid gap-4 sm:grid-cols-3">
            {Array.from({ length: 3 }).map((_, i) => (
              <div key={i} className="rounded-xl border bg-card p-4">
                <div className="h-6 w-24 bg-muted rounded" />
                <div className="mt-2 h-10 w-16 bg-muted rounded" />
              </div>
            ))}
          </div>
          <div className="rounded-xl border bg-card p-4">
            <div className="h-10 bg-muted rounded" />
          </div>
          <div className="rounded-xl border bg-card overflow-hidden">
            <div className="h-48 bg-muted" />
          </div>
        </div>
      </div>
    );
  }

  if (error && members.length === 0) {
    return (
      <ErrorState
        title="Failed to load team"
        message="Unable to fetch team members from the server."
        onRetry={refetch}
      />
    );
  }

  return (
    <div className="p-4 md:p-6 space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <div className="flex items-center gap-2">
            <Users className="h-5 w-5 text-primary" />
            <h2 className="text-lg font-semibold">Team</h2>
          </div>
          <p className="mt-1 text-sm text-muted-foreground">
            Manage members and their permissions
          </p>
        </div>
        <Button size="sm" className="gap-1.5" onClick={() => setShowInviteModal(true)}>
          <Plus className="h-3.5 w-3.5" />
          Invite Member
        </Button>
      </div>

      {/* Stats */}
      <div className="grid gap-4 sm:grid-cols-3">
        {[
          { label: 'Total Members', value: stats.total, icon: Users, color: 'indigo' },
          { label: 'Active', value: stats.active, icon: UserCheck, color: 'emerald' },
          { label: 'Pending Invites', value: stats.invited, icon: Shield, color: 'amber' },
        ].map((stat) => (
          <div key={stat.label} className="rounded-xl border bg-card p-4">
            <div className="flex items-center gap-2">
              <stat.icon className={cn('h-5 w-5', `text-${stat.color}-600`)} />
              <div className="text-2xl font-bold tracking-tight">{stat.value}</div>
            </div>
            <div className="mt-1 text-xs text-muted-foreground">{stat.label}</div>
          </div>
        ))}
      </div>

      {/* Invite bar */}
      <div className="flex flex-col gap-2 rounded-xl border bg-card p-4 sm:flex-row">
        <Input placeholder="email@company.com" className="flex-1" value={inviteEmail} onChange={(e) => setInviteEmail(e.target.value)} />
        <Select value={inviteRole} onValueChange={(value) => setInviteRole(value as 'admin' | 'editor' | 'viewer')}>
          <SelectTrigger className="w-full sm:w-[140px]">
            <SelectValue placeholder="Role" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="admin">Admin</SelectItem>
            <SelectItem value="editor">Editor</SelectItem>
            <SelectItem value="viewer">Viewer</SelectItem>
          </SelectContent>
        </Select>
        <Button className="gap-1.5" onClick={() => setShowInviteModal(true)}>
          <Mail className="h-3.5 w-3.5" />
          Send Invite
        </Button>
      </div>

      {/* Members table */}
      <div className="rounded-xl border bg-card overflow-hidden">
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Member</TableHead>
              <TableHead className="hidden sm:table-cell">Role</TableHead>
              <TableHead>Status</TableHead>
              <TableHead className="hidden md:table-cell">Last Active</TableHead>
              <TableHead className="text-right"></TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {members.length === 0 ? (
              <TableRow>
                <TableCell colSpan={5} className="py-12 text-center text-sm text-muted-foreground">
                  No team members yet. Invite your first member to get started.
                </TableCell>
              </TableRow>
            ) : (
              members.map((member) => (
                <TableRow key={member.id}>
                  <TableCell>
                    <div className="flex items-center gap-3">
                      <Avatar className="h-9 w-9">
                        <AvatarImage src={member.avatar_url} />
                        <AvatarFallback>{member.full_name.split(' ').map((n) => n[0]).join('')}</AvatarFallback>
                      </Avatar>
                      <div>
                        <div className="text-sm font-medium">{member.full_name}</div>
                        <div className="text-xs text-muted-foreground">{member.email}</div>
                      </div>
                    </div>
                  </TableCell>
                  <TableCell className="hidden sm:table-cell">
                    {editingId === member.id ? (
                      <Select value={editingRole} onValueChange={(value) => setEditingRole(value as 'admin' | 'editor' | 'viewer')}>
                        <SelectTrigger className="w-[120px]">
                          <SelectValue />
                        </SelectTrigger>
                        <SelectContent>
                          <SelectItem value="admin">Admin</SelectItem>
                          <SelectItem value="editor">Editor</SelectItem>
                          <SelectItem value="viewer">Viewer</SelectItem>
                        </SelectContent>
                      </Select>
                    ) : (
                      <Badge variant="secondary" className={cn(
                        'text-xs',
                        member.role === 'admin' && 'bg-indigo-500/10 text-indigo-600',
                        member.role === 'editor' && 'bg-emerald-500/10 text-emerald-600',
                        member.role === 'viewer' && 'bg-muted text-muted-foreground',
                      )}>
                        {member.role.charAt(0).toUpperCase() + member.role.slice(1)}
                      </Badge>
                    )}
                  </TableCell>
                  <TableCell>
                    {member.status === 'active' ? (
                      <Badge variant="secondary" className="gap-1 text-xs bg-emerald-500/10 text-emerald-600">
                        <span className="h-1.5 w-1.5 rounded-full bg-emerald-500" />
                        Active
                      </Badge>
                    ) : member.status === 'invited' ? (
                      <Badge variant="secondary" className="gap-1 text-xs bg-amber-500/10 text-amber-600">
                        <span className="h-1.5 w-1.5 rounded-full bg-amber-500" />
                        Invited
                      </Badge>
                    ) : (
                      <Badge variant="secondary" className="gap-1 text-xs bg-muted text-muted-foreground">
                        <span className="h-1.5 w-1.5 rounded-full bg-muted-foreground" />
                        Suspended
                      </Badge>
                    )}
                  </TableCell>
                  <TableCell className="hidden md:table-cell text-sm text-muted-foreground">
                    {member.last_active_at ? new Date(member.last_active_at).toLocaleDateString() : '—'}
                  </TableCell>
                  <TableCell className="text-right">
                    <div className="flex items-center justify-end gap-1">
                      {editingId === member.id ? (
                        <>
                          <Button variant="ghost" size="icon" className="h-8 w-8" onClick={() => handleSaveEdit({ ...member, role: editingRole })}>
                            <UserCheck className="h-4 w-4 text-emerald-600" />
                          </Button>
                          <Button variant="ghost" size="icon" className="h-8 w-8" onClick={() => setEditingId(null)}>
                            <UserX className="h-4 w-4 text-muted-foreground" />
                          </Button>
                        </>
                      ) : (
                        <>
                          <Button variant="ghost" size="icon" className="h-8 w-8" onClick={() => handleStartEdit(member)}>
                            <Edit2 className="h-4 w-4 text-muted-foreground" />
                          </Button>
                          {member.status === 'active' && (
                            <Button variant="ghost" size="icon" className="h-8 w-8" onClick={() => handleStatusChange(member, 'suspended')}>
                              <Shield className="h-4 w-4 text-amber-600" />
                            </Button>
                          )}
                          {member.status === 'suspended' && (
                            <Button variant="ghost" size="icon" className="h-8 w-8" onClick={() => handleStatusChange(member, 'active')}>
                              <UserCheck className="h-4 w-4 text-emerald-600" />
                            </Button>
                          )}
                          <Button variant="ghost" size="icon" className="h-8 w-8" onClick={() => handleRemove(member)}>
                            <Trash2 className="h-4 w-4 text-red-500" />
                          </Button>
                        </>
                      )}
                    </div>
                  </TableCell>
                </TableRow>
              )))}
            </TableBody>
          </Table>
        </div>
      </div>
  );
}