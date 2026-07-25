// @/lib/api/query.ts
import { QueryClient, QueryClientConfig, DefaultOptions } from '@tanstack/react-query';
import { apiClient } from './client';
import { env } from '@/config/env';

const defaultOptions: DefaultOptions = {
  queries: {
    staleTime: 1000 * 60 * 5, // 5 minutes
    gcTime: 1000 * 60 * 30, // 30 minutes
    retry: (failureCount: number, error: unknown) => {
      if (failureCount >= 3) return false;
      if (error && typeof error === 'object' && 'statusCode' in error) {
        const statusCode = (error as { statusCode: number }).statusCode;
        return ![401, 403, 404, 422].includes(statusCode);
      }
      return true;
    },
    retryDelay: (attemptIndex: number) => Math.min(1000 * 2 ** attemptIndex, 30000),
    refetchOnWindowFocus: env.NEXT_PUBLIC_ENABLE_DEBUG_MODE,
    refetchOnReconnect: true,
    refetchOnMount: true,
  },
  mutations: {
    retry: 1,
    retryDelay: 1000,
  },
};

const queryClientConfig: QueryClientConfig = {
  defaultOptions,
};

export const queryClient = new QueryClient(queryClientConfig);

export const queryKeys = {
  auth: {
    user: () => ['auth', 'user'] as const,
    session: () => ['auth', 'session'] as const,
    organizations: () => ['auth', 'organizations'] as const,
    organization: (id: string) => ['auth', 'organizations', id] as const,
  },
  chat: {
    conversations: (organizationId: string) => ['chat', 'conversations', organizationId] as const,
    conversation: (id: string) => ['chat', 'conversation', id] as const,
    messages: (conversationId: string) => ['chat', 'messages', conversationId] as const,
  },
  sql: {
    workspaces: (organizationId: string) => ['sql', 'workspaces', organizationId] as const,
    workspace: (id: string) => ['sql', 'workspace', id] as const,
    queries: (workspaceId: string) => ['sql', 'queries', workspaceId] as const,
    query: (id: string) => ['sql', 'query', id] as const,
    results: (queryId: string) => ['sql', 'results', queryId] as const,
  },
  python: {
    workspaces: (organizationId: string) => ['python', 'workspaces', organizationId] as const,
    workspace: (id: string) => ['python', 'workspace', id] as const,
    notebooks: (workspaceId: string) => ['python', 'notebooks', workspaceId] as const,
    notebook: (id: string) => ['python', 'notebook', id] as const,
    executions: (notebookId: string) => ['python', 'executions', notebookId] as const,
  },
  dashboard: {
    dashboards: (organizationId: string) => ['dashboard', 'dashboards', organizationId] as const,
    dashboard: (id: string) => ['dashboard', 'dashboard', id] as const,
    widgets: (dashboardId: string) => ['dashboard', 'widgets', dashboardId] as const,
  },
  reports: {
    reports: (organizationId: string) => ['reports', 'reports', organizationId] as const,
    report: (id: string) => ['reports', 'report', id] as const,
    executions: (reportId: string) => ['reports', 'executions', reportId] as const,
  },
  files: {
    files: (organizationId: string) => ['files', 'files', organizationId] as const,
    file: (id: string) => ['files', 'file', id] as const,
    folders: (organizationId: string) => ['files', 'folders', organizationId] as const,
  },
  teams: {
    teams: (organizationId: string) => ['teams', 'teams', organizationId] as const,
    team: (id: string) => ['teams', 'team', id] as const,
    members: (teamId: string) => ['teams', 'members', teamId] as const,
  },
  platform: {
    settings: (organizationId: string) => ['platform', 'settings', organizationId] as const,
    capabilities: (organizationId: string) => ['platform', 'capabilities', organizationId] as const,
    licensing: (organizationId: string) => ['platform', 'licensing', organizationId] as const,
  },
} as const;

export function invalidateQueries(queryKey: readonly unknown[]): void {
  queryClient.invalidateQueries({ queryKey });
}

export function setQueryData<T>(queryKey: readonly unknown[], data: T): void {
  queryClient.setQueryData(queryKey, data);
}

export function getQueryData<T>(queryKey: readonly unknown[]): T | undefined {
  return queryClient.getQueryData<T>(queryKey);
}

export function removeQueries(queryKey: readonly unknown[]): void {
  queryClient.removeQueries({ queryKey });
}

export function prefetchQuery<T>(queryKey: readonly unknown[], queryFn: () => Promise<T>): void {
  queryClient.prefetchQuery({ queryKey, queryFn });
}

export { apiClient } from './client';