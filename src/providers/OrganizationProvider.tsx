// @/providers/OrganizationProvider.tsx
'use client';

import { createContext, useContext, useEffect, useState, type ReactNode } from 'react';
import { queryClient } from '@/lib/api/query';
import { queryKeys } from '@/lib/api/query';
import { supabase } from '@/lib/supabase/client';
import type { Organization, OrganizationMember } from '@/lib/supabase/types';

interface OrganizationContextValue {
  currentOrganization: Organization | null;
  organizations: Organization[];
  membership: OrganizationMember | null;
  isLoading: boolean;
  error: Error | null;
  switchOrganization: (organizationId: string) => Promise<void>;
  createOrganization: (data: { name: string; slug: string }) => Promise<Organization>;
  updateOrganization: (id: string, data: Partial<Organization>) => Promise<Organization>;
  inviteMember: (organizationId: string, email: string, role: string) => Promise<void>;
  removeMember: (organizationId: string, userId: string) => Promise<void>;
  updateMemberRole: (organizationId: string, userId: string, role: string) => Promise<void>;
  refreshOrganizations: () => Promise<void>;
}

const OrganizationContext = createContext<OrganizationContextValue | null>(null);

interface OrganizationProviderProps {
  children: ReactNode;
}

export function OrganizationProvider({ children }: OrganizationProviderProps) {
  const [currentOrganization, setCurrentOrganization] = useState<Organization | null>(null);
  const [organizations, setOrganizations] = useState<Organization[]>([]);
  const [membership, setMembership] = useState<OrganizationMember | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<Error | null>(null);

  const fetchOrganizations = async () => {
    try {
      setIsLoading(true);
      setError(null);

      const { data: { user } } = await supabase.auth.getUser();
      if (!user) {
        setOrganizations([]);
        setCurrentOrganization(null);
        setMembership(null);
        return;
      }

      const { data, error: orgError } = await supabase
        .from('organization_members')
        .select(`
          organization_id,
          role,
          status,
          organizations:organization_id (
            id,
            name,
            slug,
            logo_url,
            settings,
            created_at,
            updated_at
          )
        `)
        .eq('user_id', user.id)
        .eq('status', 'active');

      if (orgError) throw orgError;

      const orgs = data?.map(item => item.organizations).filter(Boolean) as Organization[] || [];
      setOrganizations(orgs);

      // Set current organization from storage or first available
      if (orgs.length > 0) {
        const storedOrgId = typeof window !== 'undefined' 
          ? localStorage.getItem('current_organization_id') 
          : null;
        
        let currentOrg = orgs.find(o => o.id === storedOrgId) || orgs[0];
        setCurrentOrganization(currentOrg);

        // Fetch membership for current org
        const { data: membershipData } = await supabase
          .from('organization_members')
          .select('*')
          .eq('organization_id', currentOrg.id)
          .eq('user_id', user.id)
          .single();
        
        setMembership(membershipData);
      }
    } catch (err) {
      setError(err instanceof Error ? err : new Error('Failed to fetch organizations'));
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchOrganizations();

    // Listen for auth changes
    const { data: { subscription } } = supabase.auth.onAuthStateChange(() => {
      fetchOrganizations();
    });

    return () => subscription.unsubscribe();
  }, []);

  const switchOrganization = async (organizationId: string) => {
    const org = organizations.find(o => o.id === organizationId);
    if (!org) throw new Error('Organization not found');

    setCurrentOrganization(org);
    if (typeof window !== 'undefined') {
      localStorage.setItem('current_organization_id', organizationId);
    }

    // Fetch membership for new org
    const { data: { user } } = await supabase.auth.getUser();
    if (user) {
      const { data: membershipData } = await supabase
        .from('organization_members')
        .select('*')
        .eq('organization_id', organizationId)
        .eq('user_id', user.id)
        .single();
      
      setMembership(membershipData);
    }

    // Invalidate all queries that depend on organization
    queryClient.invalidateQueries({ queryKey: queryKeys.auth.organizations() });
  };

  const createOrganization = async (data: { name: string; slug: string }) => {
    const { data: { user } } = await supabase.auth.getUser();
    if (!user) throw new Error('Not authenticated');

    const { data: org, error } = await supabase
      .from('organizations')
      .insert({
        name: data.name,
        slug: data.slug,
        created_by: user.id,
      })
      .select()
      .single();

    if (error) throw error;

    // Add creator as owner
    await supabase
      .from('organization_members')
      .insert({
        organization_id: org.id,
        user_id: user.id,
        role: 'owner',
        status: 'active',
      });

    await fetchOrganizations();
    await switchOrganization(org.id);
    return org;
  };

  const updateOrganization = async (id: string, data: Partial<Organization>) => {
    const { data: org, error } = await supabase
      .from('organizations')
      .update(data)
      .eq('id', id)
      .select()
      .single();

    if (error) throw error;
    await fetchOrganizations();
    return org;
  };

  const inviteMember = async (organizationId: string, email: string, role: string) => {
    const { error } = await supabase
      .from('invitations')
      .insert({
        organization_id: organizationId,
        email,
        role,
        invited_by: (await supabase.auth.getUser()).data.user?.id,
      });

    if (error) throw error;
  };

  const removeMember = async (organizationId: string, userId: string) => {
    const { error } = await supabase
      .from('organization_members')
      .delete()
      .eq('organization_id', organizationId)
      .eq('user_id', userId);

    if (error) throw error;
    await fetchOrganizations();
  };

  const updateMemberRole = async (organizationId: string, userId: string, role: string) => {
    const { error } = await supabase
      .from('organization_members')
      .update({ role })
      .eq('organization_id', organizationId)
      .eq('user_id', userId);

    if (error) throw error;
    await fetchOrganizations();
  };

  const refreshOrganizations = async () => {
    await fetchOrganizations();
  };

  const value: OrganizationContextValue = {
    currentOrganization,
    organizations,
    membership,
    isLoading,
    error,
    switchOrganization,
    createOrganization,
    updateOrganization,
    inviteMember,
    removeMember,
    updateMemberRole,
    refreshOrganizations,
  };

  return (
    <OrganizationContext.Provider value={value}>
      {children}
    </OrganizationContext.Provider>
  );
}

export function useOrganization(): OrganizationContextValue {
  const context = useContext(OrganizationContext);
  if (!context) {
    throw new Error('useOrganization must be used within an OrganizationProvider');
  }
  return context;
}

export { OrganizationContext };