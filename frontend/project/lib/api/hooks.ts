/**
 * React Query Hooks for Backend API
 * 
 * Provides typed hooks for all backend endpoints with:
 * - Automatic caching and background refetching
 * - Optimistic updates for mutations
 * - Error handling and retry logic
 * - Pagination support
 * - Capability/license gating awareness
 */

import {
  useQuery,
  useMutation,
  useQueryClient,
  UseQueryOptions,
  UseMutationOptions,
} from '@tanstack/react-query';
import { apiClient, apiGet, apiPost, apiPatch, apiDelete, apiUpload, apiDownload, authApi } from './client';
import {
  // Types
  ChatSession,
  ChatMessage,
  SendMessageRequest,
  SendMessageResponse,
  File as FileMeta,
  FileUploadResponse,
  Report,
  ReportCreate,
  DashboardSummary,
  KPIData,
  RevenueDataPoint,
  SegmentDataPoint,
  ChurnDataPoint,
  FunnelDataPoint,
  DataSource,
  DataSourceCreate,
  DataSourceUpdate,
  ConnectorMetadata,
  SQLSchema,
  SQLResult,
  SQLQueryHistory,
  SQLExecuteRequest,
  SQLExplainRequest,
  SQLExplainResponse,
  Insight,
  InsightSummary,
  Automation,
  AutomationCreate,
  AutomationUpdate,
  ScheduledReport,
  ScheduledReportCreate,
  TeamMember,
  TeamInvite,
  TeamMemberUpdate,
  ApiKey,
  ApiKeyCreate,
  ApiKeyCreateResponse,
  Integration,
  IntegrationConfig,
  UserProfile,
  WorkspaceSettings,
  NotificationSettings,
  SecuritySettings,
  BillingSettings,
  PlanSchema,
  CapabilitySchema,
  CapabilityResolution,
  LicenseInfo,
  LicenseUpdateRequest,
  OrganizationSettings,
  OrganizationSettingsUpdate,
  QuotaInfo,
  QuotaCheckRequest,
  QuotaCheckResponse,
  ToolInfo,
  ToolMetadata,
  ToolHealth,
  AnalysisRequest,
  AnalysisResult,
  PageParams,
  Page,
  Organization,
  ApiError,
} from './types';
import { queryKeys } from './types';

// ============================================================================
// Helper: Handle API Error Responses
// ============================================================================

const handleApiError = (error: unknown): Error => {
  if (error && typeof error === 'object' && 'response' in error) {
    const axiosError = error as { response?: { data?: { error?: { message: string } } } };
    return new Error(axiosError.response?.data?.error?.message || 'An error occurred');
  }
  return error instanceof Error ? error : new Error('An unknown error occurred');
};

// ============================================================================
// Authentication Hooks
// ============================================================================

export function useLogin() {
  return useMutation({
    mutationFn: async ({ email, password }: { email: string; password: string }) => {
      const response = await authApi.login(email, password);
      return response;
    },
  });
}

export function useRegister() {
  return useMutation({
    mutationFn: async ({ email, password, fullName }: { email: string; password: string; fullName: string }) => {
      const response = await authApi.register(email, password, fullName);
      return response;
    },
  });
}

export function useLogout() {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: authApi.logout,
    onSuccess: () => {
      queryClient.clear();
    },
  });
}

export function useAuth() {
  return useQuery({
    queryKey: queryKeys.auth.me,
    queryFn: async () => {
      // First check if we have the cookie - if not, return null immediately
      if (typeof document !== 'undefined') {
        const cookies = document.cookie.split(';');
        const hasAccessToken = cookies.some(c => c.trim().startsWith('access_token='));
        if (!hasAccessToken) {
          return null;
        }
      }
      
      // Only make the API call if we have a token
      try {
        const response = await apiGet<{ success: boolean; data: UserProfile }>('/auth/me');
        return response.data;
      } catch {
        return null;
      }
    },
    staleTime: 5 * 60 * 1000, // 5 minutes
    retry: 1, // Only retry once
    retryDelay: 1000, // Wait 1 second before retry
    enabled: typeof document !== 'undefined', // Only run in browser
    gcTime: 10 * 60 * 1000, // Cache for 10 minutes
  });
}

// ============================================================================
// Organization Hooks
// ============================================================================

export function useCurrentOrganization() {
  return useQuery({
    queryKey: queryKeys.org.current,
    queryFn: async () => {
      // This would fetch current organization
      const response = await apiGet<{ success: boolean; data: Organization }>('/organizations/me');
      return response.data;
    },
    staleTime: 10 * 60 * 1000,
  });
}

export function useOrganizationSettings() {
  return useQuery({
    queryKey: queryKeys.org.settings,
    queryFn: async () => {
      const response = await apiGet<{ success: boolean; data: OrganizationSettings }>('/platform/settings');
      return response.data;
    },
    staleTime: 5 * 60 * 1000,
  });
}

export function useUpdateOrganizationSettings() {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: async (update: OrganizationSettingsUpdate) => {
      const response = await apiPatch<{ success: boolean; data: OrganizationSettings }>(
        '/platform/settings',
        update
      );
      return response.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.org.settings });
    },
  });
}

// ============================================================================
// Chat Hooks
// ============================================================================

export function useChatSessions(page = 1, pageSize = 50) {
  return useQuery({
    queryKey: queryKeys.chat.sessions(page, pageSize),
    queryFn: async () => {
      const response = await apiGet<{ success: boolean; data: Page<ChatSession> }>(
        '/chat/sessions',
        { page, page_size: pageSize }
      );
      return response.data;
    },
    staleTime: 30 * 1000,
  });
}

export function useChatSession(sessionId: string) {
  return useQuery({
    queryKey: queryKeys.chat.session(sessionId),
    queryFn: async () => {
      const response = await apiGet<{ success: boolean; data: ChatSession }>(`/chat/sessions/${sessionId}`);
      return response.data;
    },
    enabled: !!sessionId,
  });
}

export function useChatMessages(sessionId: string) {
  return useQuery({
    queryKey: queryKeys.chat.messages(sessionId),
    queryFn: async () => {
      const response = await apiGet<{ success: boolean; data: ChatMessage[] }>(
        `/chat/sessions/${sessionId}/messages`
      );
      return response.data;
    },
    enabled: !!sessionId,
    staleTime: 10 * 1000,
  });
}

export function useCreateChatSession() {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: async (title?: string) => {
      const response = await apiPost<{ success: boolean; data: ChatSession }>(
        '/chat/sessions',
        { title: title || 'New conversation' }
      );
      return response.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.chat.sessions() });
    },
  });
}

export function useSendChatMessage() {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: async ({ sessionId, content }: { sessionId: string; content: string }) => {
      const response = await apiPost<{ success: boolean; data: SendMessageResponse }>(
        `/chat/sessions/${sessionId}/messages`,
        { content }
      );
      return response.data;
    },
    onSuccess: (data, variables) => {
      queryClient.invalidateQueries({ queryKey: queryKeys.chat.messages(variables.sessionId) });
    },
  });
}

export function useChatTools() {
  return useQuery({
    queryKey: queryKeys.chat.tools,
    queryFn: async () => {
      const response = await apiGet<{ success: boolean; data: ToolInfo[] }>('/tools');
      return response.data;
    },
    staleTime: 10 * 60 * 1000,
  });
}

// ============================================================================
// File Hooks
// ============================================================================

export function useFiles(page = 1, pageSize = 50) {
  return useQuery({
    queryKey: queryKeys.files.list(page, pageSize),
    queryFn: async () => {
      const response = await apiGet<{ success: boolean; data: Page<FileMeta> }>(
        '/files',
        { page, page_size: pageSize }
      );
      return response.data;
    },
    staleTime: 30 * 1000,
  });
}

export function useFile(fileId: string) {
  return useQuery({
    queryKey: queryKeys.files.detail(fileId),
    queryFn: async () => {
      const response = await apiGet<{ success: boolean; data: FileMeta }>(`/files/${fileId}`);
      return response.data;
    },
    enabled: !!fileId,
  });
}

export function useUploadFile() {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: async ({
      file,
      onProgress,
    }: {
      file: File;
      onProgress?: (progress: number) => void;
    }): Promise<{ success: boolean; data: FileUploadResponse }> => {
      return apiUpload<{ success: boolean; data: FileUploadResponse }>(
        '/files',
        file,
        onProgress
      );
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.files.list() });
    },
  });
}

export function useDeleteFile() {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: async (fileId: string) => {
      await apiDelete(`/files/${fileId}`);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.files.list() });
    },
  });
}

export function useDownloadFile() {
  return useMutation({
    mutationFn: async ({ fileId, filename }: { fileId: string; filename?: string }) => {
      await apiDownload(`/files/${fileId}/download`, filename || `file-${fileId}`);
    },
  });
}

// ============================================================================
// Reports Hooks
// ============================================================================

export function useReports(page = 1, pageSize = 20, filters?: Record<string, unknown>) {
  return useQuery({
    queryKey: queryKeys.reports.list(page, pageSize, filters),
    queryFn: async () => {
      const params = new URLSearchParams();
      params.set('page', page.toString());
      params.set('page_size', pageSize.toString());
      if (filters) {
        Object.entries(filters).forEach(([key, value]) => {
          params.set(key, String(value));
        });
      }
      const response = await apiGet<{ success: boolean; data: Page<Report> }>(
        `/reports?${params.toString()}`
      );
      return response.data;
    },
    staleTime: 30 * 1000,
  });
}

export function useReport(reportId: string) {
  return useQuery({
    queryKey: queryKeys.reports.detail(reportId),
    queryFn: async () => {
      const response = await apiGet<{ success: boolean; data: Report }>(`/reports/${reportId}`);
      return response.data;
    },
    enabled: !!reportId,
  });
}

export function useCreateReport() {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: async (report: ReportCreate) => {
      const response = await apiPost<{ success: boolean; data: Report }>('/reports', report);
      return response.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.reports.list() });
    },
  });
}

export function useDeleteReport() {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: async (reportId: string) => {
      await apiDelete(`/reports/${reportId}`);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.reports.list() });
    },
  });
}

export function useDownloadReport() {
  return useMutation({
    mutationFn: async (reportId: string) => {
      // Assuming backend has a download endpoint
      await apiDownload(`/reports/${reportId}/download`, `report-${reportId}.pdf`);
    },
  });
}

// ============================================================================
// Dashboard Hooks
// ============================================================================

export function useDashboardSummary() {
  return useQuery({
    queryKey: queryKeys.dashboard.summary,
    queryFn: async () => {
      const response = await apiGet<{ success: boolean; data: DashboardSummary }>('/dashboard/summary');
      return response.data;
    },
    staleTime: 60 * 1000,
  });
}

export function useKPIs() {
  return useQuery({
    queryKey: queryKeys.dashboard.kpis,
    queryFn: async () => {
      const response = await apiGet<{ success: boolean; data: KPIData[] }>('/dashboard/kpis');
      return response.data;
    },
    staleTime: 60 * 1000,
  });
}

export function useRevenueData() {
  return useQuery({
    queryKey: queryKeys.dashboard.revenue,
    queryFn: async () => {
      const response = await apiGet<{ success: boolean; data: RevenueDataPoint[] }>('/dashboard/revenue');
      return response.data;
    },
    staleTime: 60 * 1000,
  });
}

export function useSegmentData() {
  return useQuery({
    queryKey: queryKeys.dashboard.segments,
    queryFn: async () => {
      const response = await apiGet<{ success: boolean; data: SegmentDataPoint[] }>('/dashboard/segments');
      return response.data;
    },
    staleTime: 60 * 1000,
  });
}

export function useChurnData() {
  return useQuery({
    queryKey: queryKeys.dashboard.churn,
    queryFn: async () => {
      const response = await apiGet<{ success: boolean; data: ChurnDataPoint[] }>('/dashboard/churn');
      return response.data;
    },
    staleTime: 60 * 1000,
  });
}

export function useFunnelData() {
  return useQuery({
    queryKey: queryKeys.dashboard.funnel,
    queryFn: async () => {
      const response = await apiGet<{ success: boolean; data: FunnelDataPoint[] }>('/dashboard/funnel');
      return response.data;
    },
    staleTime: 60 * 1000,
  });
}

// ============================================================================
// Data Sources Hooks
// ============================================================================

export function useDataSources() {
  return useQuery({
    queryKey: queryKeys.dataSources.list,
    queryFn: async () => {
      const response = await apiGet<{ success: boolean; data: DataSource[] }>('/data-sources');
      return response.data;
    },
    staleTime: 60 * 1000,
  });
}

export function useDataSource(dataSourceId: string) {
  return useQuery({
    queryKey: queryKeys.dataSources.detail(dataSourceId),
    queryFn: async () => {
      const response = await apiGet<{ success: boolean; data: DataSource }>(`/data-sources/${dataSourceId}`);
      return response.data;
    },
    enabled: !!dataSourceId,
  });
}

export function useCreateDataSource() {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: async (dataSource: DataSourceCreate) => {
      const response = await apiPost<{ success: boolean; data: DataSource }>('/data-sources', dataSource);
      return response.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.dataSources.list });
    },
  });
}

export function useUpdateDataSource() {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: async ({ id, data }: { id: string; data: DataSourceUpdate }) => {
      const response = await apiPatch<{ success: boolean; data: DataSource }>(
        `/data-sources/${id}`,
        data
      );
      return response.data;
    },
    onSuccess: (_, variables) => {
      queryClient.invalidateQueries({ queryKey: queryKeys.dataSources.list });
      queryClient.invalidateQueries({ queryKey: queryKeys.dataSources.detail(variables.id) });
    },
  });
}

export function useDeleteDataSource() {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: async (id: string) => {
      await apiDelete(`/data-sources/${id}`);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.dataSources.list });
    },
  });
}

export function useAvailableConnectors() {
  return useQuery({
    queryKey: queryKeys.dataSources.connectors,
    queryFn: async () => {
      const response = await apiGet<{ success: boolean; data: ConnectorMetadata[] }>('/platform/connectors');
      return response.data;
    },
    staleTime: 10 * 60 * 1000,
  });
}

// ============================================================================
// SQL Workspace Hooks
// ============================================================================

export function useSQLSchema() {
  return useQuery({
    queryKey: queryKeys.sql.schema,
    queryFn: async () => {
      const response = await apiGet<{ success: boolean; data: SQLSchema }>('/sql/schema');
      return response.data;
    },
    staleTime: 10 * 60 * 1000,
  });
}

export function useSQLHistory() {
  return useQuery({
    queryKey: queryKeys.sql.history,
    queryFn: async () => {
      const response = await apiGet<{ success: boolean; data: SQLQueryHistory[] }>('/sql/history');
      return response.data;
    },
    staleTime: 30 * 1000,
  });
}

export function useExecuteSQL() {
  return useMutation({
    mutationFn: async (request: SQLExecuteRequest) => {
      const response = await apiPost<{ success: boolean; data: SQLResult }>('/sql/execute', request);
      return response.data;
    },
  });
}

export function useExplainSQL() {
  return useMutation({
    mutationFn: async (request: SQLExplainRequest) => {
      const response = await apiPost<{ success: boolean; data: SQLExplainResponse }>('/sql/explain', request);
      return response.data;
    },
  });
}

// ============================================================================
// Insights Hooks
// ============================================================================

export function useInsights() {
  return useQuery({
    queryKey: queryKeys.insights.list,
    queryFn: async () => {
      const response = await apiGet<{ success: boolean; data: Insight[] }>('/insights');
      return response.data;
    },
    staleTime: 60 * 1000,
  });
}

export function useInsightSummary() {
  return useQuery({
    queryKey: queryKeys.insights.summary,
    queryFn: async () => {
      const response = await apiGet<{ success: boolean; data: InsightSummary }>('/insights/summary');
      return response.data;
    },
    staleTime: 60 * 1000,
  });
}

export function useInsight(insightId: string) {
  return useQuery({
    queryKey: queryKeys.insights.detail(insightId),
    queryFn: async () => {
      const response = await apiGet<{ success: boolean; data: Insight }>(`/insights/${insightId}`);
      return response.data;
    },
    enabled: !!insightId,
  });
}

export function useDismissInsight() {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: async (insightId: string) => {
      await apiPost(`/insights/${insightId}/dismiss`);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.insights.list });
      queryClient.invalidateQueries({ queryKey: queryKeys.insights.summary });
    },
  });
}

// ============================================================================
// Automations Hooks
// ============================================================================

export function useAutomations() {
  return useQuery({
    queryKey: queryKeys.automations.list,
    queryFn: async () => {
      const response = await apiGet<{ success: boolean; data: Automation[] }>('/automations');
      return response.data;
    },
    staleTime: 60 * 1000,
  });
}

export function useAutomation(automationId: string) {
  return useQuery({
    queryKey: queryKeys.automations.detail(automationId),
    queryFn: async () => {
      const response = await apiGet<{ success: boolean; data: Automation }>(`/automations/${automationId}`);
      return response.data;
    },
    enabled: !!automationId,
  });
}

export function useCreateAutomation() {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: async (automation: AutomationCreate) => {
      const response = await apiPost<{ success: boolean; data: Automation }>('/automations', automation);
      return response.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.automations.list });
    },
  });
}

export function useUpdateAutomation() {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: async ({ id, data }: { id: string; data: AutomationUpdate }) => {
      const response = await apiPatch<{ success: boolean; data: Automation }>(
        `/automations/${id}`,
        data
      );
      return response.data;
    },
    onSuccess: (_, variables) => {
      queryClient.invalidateQueries({ queryKey: queryKeys.automations.list });
      queryClient.invalidateQueries({ queryKey: queryKeys.automations.detail(variables.id) });
    },
  });
}

export function useDeleteAutomation() {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: async (id: string) => {
      await apiDelete(`/automations/${id}`);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.automations.list });
    },
  });
}

export function useRunAutomation() {
  return useMutation({
    mutationFn: async (id: string) => {
      const response = await apiPost<{ success: boolean; data: { run_id: string } }>(
        `/automations/${id}/run`
      );
      return response.data;
    },
  });
}

// ============================================================================
// Scheduled Reports Hooks
// ============================================================================

export function useScheduledReports() {
  return useQuery({
    queryKey: queryKeys.scheduledReports.list,
    queryFn: async () => {
      const response = await apiGet<{ success: boolean; data: ScheduledReport[] }>('/scheduled-reports');
      return response.data;
    },
    staleTime: 60 * 1000,
  });
}

export function useScheduledReport(id: string) {
  return useQuery({
    queryKey: queryKeys.scheduledReports.detail(id),
    queryFn: async () => {
      const response = await apiGet<{ success: boolean; data: ScheduledReport }>(`/scheduled-reports/${id}`);
      return response.data;
    },
    enabled: !!id,
  });
}

export function useCreateScheduledReport() {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: async (report: ScheduledReportCreate) => {
      const response = await apiPost<{ success: boolean; data: ScheduledReport }>(
        '/scheduled-reports',
        report
      );
      return response.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.scheduledReports.list });
    },
  });
}

export function useDeleteScheduledReport() {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: async (id: string) => {
      await apiDelete(`/scheduled-reports/${id}`);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.scheduledReports.list });
    },
  });
}

// ============================================================================
// Team Hooks
// ============================================================================

export function useTeamMembers() {
  return useQuery({
    queryKey: queryKeys.team.members,
    queryFn: async () => {
      const response = await apiGet<{ success: boolean; data: TeamMember[] }>('/team');
      return response.data;
    },
    staleTime: 60 * 1000,
  });
}

export function useInviteTeamMember() {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: async (invite: TeamInvite) => {
      const response = await apiPost<{ success: boolean; data: TeamMember }>('/team/invite', invite);
      return response.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.team.members });
    },
  });
}

export function useUpdateTeamMember() {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: async ({ id, data }: { id: string; data: TeamMemberUpdate }) => {
      const response = await apiPatch<{ success: boolean; data: TeamMember }>(`/team/${id}`, data);
      return response.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.team.members });
    },
  });
}

export function useRemoveTeamMember() {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: async (id: string) => {
      await apiDelete(`/team/${id}`);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.team.members });
    },
  });
}

// ============================================================================
// API Keys Hooks
// ============================================================================

export function useApiKeys() {
  return useQuery({
    queryKey: queryKeys.apiKeys.list,
    queryFn: async () => {
      const response = await apiGet<{ success: boolean; data: ApiKey[] }>('/api-keys');
      return response.data;
    },
    staleTime: 60 * 1000,
  });
}

export function useCreateApiKey() {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: async (key: ApiKeyCreate) => {
      const response = await apiPost<{ success: boolean; data: ApiKeyCreateResponse }>('/api-keys', key);
      return response.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.apiKeys.list });
    },
  });
}

export function useDeleteApiKey() {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: async (id: string) => {
      await apiDelete(`/api-keys/${id}`);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.apiKeys.list });
    },
  });
}

// ============================================================================
// Integrations Hooks
// ============================================================================

export function useIntegrations() {
  return useQuery({
    queryKey: queryKeys.integrations.list,
    queryFn: async () => {
      const response = await apiGet<{ success: boolean; data: Integration[] }>('/integrations');
      return response.data;
    },
    staleTime: 60 * 1000,
  });
}

export function useConnectIntegration() {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: async (config: IntegrationConfig) => {
      const response = await apiPost<{ success: boolean; data: Integration }>('/integrations', config);
      return response.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.integrations.list });
    },
  });
}

export function useDisconnectIntegration() {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: async (id: string) => {
      await apiDelete(`/integrations/${id}`);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.integrations.list });
    },
  });
}

// ============================================================================
// Platform / Licensing Hooks
// ============================================================================

export function usePlans() {
  return useQuery({
    queryKey: queryKeys.platform.plans,
    queryFn: async () => {
      const response = await apiGet<{ success: boolean; data: { plans: PlanSchema[] } }>('/platform/plans');
      return response.data.plans;
    },
    staleTime: 10 * 60 * 1000,
  });
}

export function useCapabilities(filters?: { category?: string; plan?: string }) {
  return useQuery({
    queryKey: queryKeys.platform.capabilities,
    queryFn: async () => {
      const params = new URLSearchParams();
      if (filters?.category) params.set('category', filters.category);
      if (filters?.plan) params.set('plan', filters.plan);
      const response = await apiGet<{ success: boolean; data: CapabilitySchema[] }>(
        `/platform/capabilities?${params.toString()}`
      );
      return response.data;
    },
    staleTime: 10 * 60 * 1000,
  });
}

export function useLicense() {
  return useQuery({
    queryKey: queryKeys.platform.license,
    queryFn: async () => {
      const response = await apiGet<{ success: boolean; data: LicenseInfo }>('/platform/license');
      return response.data;
    },
    staleTime: 60 * 1000,
  });
}

export function useUpdateLicense() {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: async (update: LicenseUpdateRequest) => {
      const response = await apiPatch<{ success: boolean; data: LicenseInfo }>(
        '/platform/license',
        update
      );
      return response.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.platform.license });
      queryClient.invalidateQueries({ queryKey: queryKeys.platform.capabilities });
    },
  });
}

export function useAvailableCapabilities() {
  return useQuery({
    queryKey: ['platform', 'capabilities', 'available'],
    queryFn: async () => {
      const response = await apiGet<{ success: boolean; data: string[] }>('/platform/capabilities/available');
      return response.data;
    },
    staleTime: 60 * 1000,
  });
}

export function useCheckCapability(capabilityId: string) {
  return useQuery({
    queryKey: queryKeys.platform.capability(capabilityId),
    queryFn: async () => {
      const response = await apiGet<{ success: boolean; data: CapabilityResolution }>(
        `/platform/capabilities/check/${capabilityId}`
      );
      return response.data;
    },
    enabled: !!capabilityId,
    staleTime: 60 * 1000,
  });
}

export function useQuota() {
  return useQuery({
    queryKey: queryKeys.platform.quota,
    queryFn: async () => {
      const response = await apiGet<{ success: boolean; data: QuotaInfo }>('/platform/quota');
      return response.data;
    },
    staleTime: 60 * 1000,
  });
}

export function useCheckQuota() {
  return useMutation({
    mutationFn: async (request: QuotaCheckRequest) => {
      const response = await apiPost<{ success: boolean; data: QuotaCheckResponse }>(
        '/platform/quota/check',
        request
      );
      return response.data;
    },
  });
}

export function usePlatformConnectors() {
  return useQuery({
    queryKey: queryKeys.platform.connectors,
    queryFn: async () => {
      const response = await apiGet<{ success: boolean; data: ConnectorMetadata[] }>('/platform/connectors');
      return response.data;
    },
    staleTime: 10 * 60 * 1000,
  });
}

// ============================================================================
// Settings Hooks
// ============================================================================

export function useUserProfile() {
  return useQuery({
    queryKey: queryKeys.settings.profile,
    queryFn: async () => {
      const response = await apiGet<{ success: boolean; data: UserProfile }>('/settings/profile');
      return response.data;
    },
    staleTime: 10 * 60 * 1000,
  });
}

export function useUpdateUserProfile() {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: async (profile: Partial<UserProfile>) => {
      const response = await apiPatch<{ success: boolean; data: UserProfile }>(
        '/settings/profile',
        profile
      );
      return response.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.settings.profile });
    },
  });
}

export function useWorkspaceSettings() {
  return useQuery({
    queryKey: queryKeys.settings.workspace,
    queryFn: async () => {
      const response = await apiGet<{ success: boolean; data: WorkspaceSettings }>('/settings/workspace');
      return response.data;
    },
    staleTime: 10 * 60 * 1000,
  });
}

export function useUpdateWorkspaceSettings() {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: async (settings: Partial<WorkspaceSettings>) => {
      const response = await apiPatch<{ success: boolean; data: WorkspaceSettings }>(
        '/settings/workspace',
        settings
      );
      return response.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.settings.workspace });
    },
  });
}

export function useNotificationSettings() {
  return useQuery({
    queryKey: queryKeys.settings.notifications,
    queryFn: async () => {
      const response = await apiGet<{ success: boolean; data: NotificationSettings }>('/settings/notifications');
      return response.data;
    },
    staleTime: 10 * 60 * 1000,
  });
}

export function useUpdateNotificationSettings() {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: async (settings: Partial<NotificationSettings>) => {
      const response = await apiPatch<{ success: boolean; data: NotificationSettings }>(
        '/settings/notifications',
        settings
      );
      return response.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.settings.notifications });
    },
  });
}

export function useSecuritySettings() {
  return useQuery({
    queryKey: queryKeys.settings.security,
    queryFn: async () => {
      const response = await apiGet<{ success: boolean; data: SecuritySettings }>('/settings/security');
      return response.data;
    },
    staleTime: 10 * 60 * 1000,
  });
}

export function useUpdateSecuritySettings() {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: async (settings: Partial<SecuritySettings>) => {
      const response = await apiPatch<{ success: boolean; data: SecuritySettings }>(
        '/settings/security',
        settings
      );
      return response.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.settings.security });
    },
  });
}

export function useBillingSettings() {
  return useQuery({
    queryKey: queryKeys.settings.billing,
    queryFn: async () => {
      // Aggregate license + quota into billing view
      const [licenseRes, quotaRes] = await Promise.all([
        apiGet<{ success: boolean; data: LicenseInfo }>('/platform/license'),
        apiGet<{ success: boolean; data: QuotaInfo }>('/platform/quota').catch(() => null),
      ]);
      const license = licenseRes.data;
      const quota = quotaRes?.data;
      const billing: BillingSettings = {
        plan: license.plan,
        status: license.status,
        billing_cycle: license.billing_cycle,
        seats: license.seats,
        used_seats: license.used_seats,
        renewal: license.subscription_ends_at
          ? new Date(license.subscription_ends_at).toLocaleDateString()
          : undefined,
        usage: quota
          ? {
              ai_queries:
                quota.limits?.max_queries_per_month != null
                  ? `${quota.current_usage?.max_queries_per_month ?? 0} / ${quota.limits.max_queries_per_month}`
                  : 'Unlimited',
              storage:
                quota.limits?.max_storage_gb != null
                  ? `${quota.current_usage?.max_storage_gb ?? 0} GB / ${quota.limits.max_storage_gb} GB`
                  : undefined,
            }
          : undefined,
      };
      return billing;
    },
    staleTime: 60 * 1000,
  });
}

// ============================================================================
// Python Analytics Engine Hooks
// ============================================================================

export function usePythonAnalysis() {
  return useMutation({
    mutationFn: async (request: AnalysisRequest) => {
      const response = await apiPost<{ success: boolean; data: AnalysisResult }>('/analytics/python', request);
      return response.data;
    },
  });
}

// ============================================================================
// Capability Gating Helper
// ============================================================================

export function useCapability(capabilityId: string) {
  return useCheckCapability(capabilityId);
}

export function useIsCapabilityAvailable(capabilityId: string): boolean {
  const { data } = useCheckCapability(capabilityId);
  return data?.available ?? false;
}

// ============================================================================
// License/Plan Helper
// ============================================================================

export function useCurrentPlan(): string | undefined {
  const { data } = useLicense();
  return data?.plan;
}

export function useIsOnPlan(plan: 'starter' | 'professional' | 'enterprise'): boolean {
  const currentPlan = useCurrentPlan();
  if (!currentPlan) return false;
  
  const hierarchy = { starter: 1, professional: 2, enterprise: 3 };
  return hierarchy[currentPlan as keyof typeof hierarchy] >= hierarchy[plan];
}

export function useLicenseStatus(): 'active' | 'trial' | 'expired' | 'grace_period' | undefined {
  const { data } = useLicense();
  return data?.status;
}

// ============================================================================
// Error Boundary Hook (for global error handling)
// ============================================================================

export function useApiErrorHandler() {
  const queryClient = useQueryClient();
  
  return (error: unknown) => {
    const apiError = handleApiError(error);
    
    // Handle specific error codes
    if ('code' in apiError) {
      const typedError = apiError as unknown as ApiError;
      
      switch (typedError.code) {
        case 'capability_denied':
        case 'license_expired':
        case 'quota_exceeded':
          // These are handled by UI via toast notifications
          break;
        case 'authentication_error':
        case 'unauthorized':
          queryClient.clear();
          document.cookie = 'access_token=; path=/; expires=Thu, 01 Jan 1970 00:00:00 GMT; SameSite=Lax';
          document.cookie = 'refresh_token=; path=/; expires=Thu, 01 Jan 1970 00:00:00 GMT; SameSite=Lax';
          window.location.href = '/login';
          break;
        case 'rate_limited':
          // Could implement retry logic here
          break;
        default:
          console.error('API Error:', typedError);
      }
    }
    
    return apiError;
  };
}

// ============================================================================
// Prefetch Helpers
// ============================================================================

export function usePrefetchData() {
  const queryClient = useQueryClient();
  
  const prefetchDashboard = () => {
    queryClient.prefetchQuery({
      queryKey: queryKeys.dashboard.summary,
      queryFn: () => apiGet<{ success: boolean; data: DashboardSummary }>('/dashboard/summary').then(r => r.data),
    });
    queryClient.prefetchQuery({
      queryKey: queryKeys.dashboard.kpis,
      queryFn: () => apiGet<{ success: boolean; data: KPIData[] }>('/dashboard/kpis').then(r => r.data),
    });
  };
  
  const prefetchChat = () => {
    queryClient.prefetchQuery({
      queryKey: queryKeys.chat.sessions(),
      queryFn: () => apiGet<{ success: boolean; data: Page<ChatSession> }>('/chat/sessions').then(r => r.data),
    });
  };
  
  const prefetchLicense = () => {
    queryClient.prefetchQuery({
      queryKey: queryKeys.platform.license,
      queryFn: () => apiGet<{ success: boolean; data: LicenseInfo }>('/platform/license').then(r => r.data),
    });
  };
  
  return { prefetchDashboard, prefetchChat, prefetchLicense };
}