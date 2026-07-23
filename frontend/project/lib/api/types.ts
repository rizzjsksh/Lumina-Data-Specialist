// ============================================================================
// API Types - Shared between Frontend and Backend
// Generated from backend OpenAPI spec / backend schemas
// ============================================================================

// -----------------------------------------------------------------------------
// Base Response Types
// -----------------------------------------------------------------------------

export interface Envelope<T> {
  success: boolean;
  data: T | null;
  message: string | null;
  meta: Record<string, unknown>;
}

export interface ErrorEnvelope {
  success: false;
  error: {
    code: string;
    message: string;
    status: number;
    details?: Record<string, unknown>;
  };
}

export type ApiResponse<T> = Envelope<T> | ErrorEnvelope;

export interface Page<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  pages: number;
}

export interface PageParams {
  page?: number;
  page_size?: number;
}

// -----------------------------------------------------------------------------
// Error Types
// -----------------------------------------------------------------------------

export interface ApiError {
  code: string;
  message: string;
  status: number;
  details?: Record<string, unknown>;
}

// -----------------------------------------------------------------------------
// Auth Types
// -----------------------------------------------------------------------------

export interface LoginRequest {
  email: string;
  password: string;
}

export interface RegisterRequest {
  email: string;
  password: string;
  full_name: string;
}

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: 'bearer';
  expires_in: number;
}

export interface User {
  id: string;
  email: string;
  full_name: string;
  role: string;
  organization_id: string;
  avatar_url?: string;
  created_at: string;
  is_active: boolean;
  preferences: Record<string, unknown>;
  last_active_at?: string;
}

// -----------------------------------------------------------------------------
// Organization Types
// -----------------------------------------------------------------------------

export interface Organization {
  id: string;
  name: string;
  slug: string;
  plan: string;
  created_at: string;
}

export interface OrganizationCreate {
  name: string;
  slug: string;
  plan?: string;
}

export interface OrganizationUpdate {
  name?: string;
  slug?: string;
  plan?: string;
}

// -----------------------------------------------------------------------------
// Chat Types
// -----------------------------------------------------------------------------

export interface ChatSession {
  id: string;
  organization_id: string;
  user_id: string;
  title: string;
  created_at: string;
  updated_at: string;
  metadata: Record<string, unknown>;
}

export interface ChatMessage {
  id: string;
  session_id: string;
  role: 'user' | 'assistant' | 'system';
  content: string;
  created_at: string;
  metadata: Record<string, unknown>;
  tool_calls: ToolCall[];
  citations: Citation[];
}

export interface ChatMessageCreate {
  content: string;
  role: 'user' | 'assistant' | 'system';
}

export interface SendMessageRequest {
  content: string;
}

export interface SendMessageResponse {
  answer: string;
  session_id: string;
  message_id: string;
  metadata?: Record<string, unknown>;
}

export interface ToolCall {
  id: string;
  name: string;
  arguments: Record<string, unknown>;
  result?: Record<string, unknown>;
  status: 'pending' | 'running' | 'completed' | 'failed';
  started_at?: string;
  completed_at?: string;
}

export interface Citation {
  type: 'file' | 'database' | 'web' | 'document';
  source_id: string;
  title: string;
  snippet: string;
  metadata: Record<string, unknown>;
}

export interface AnalysisStep {
  label: string;
  description: string;
  status: 'pending' | 'running' | 'completed' | 'failed';
  started_at?: string;
  completed_at?: string;
  metadata?: Record<string, unknown>;
}

// -----------------------------------------------------------------------------
// File Types
// -----------------------------------------------------------------------------

export interface File {
  id: string;
  organization_id: string;
  user_id: string;
  filename: string;
  storage_key: string;
  content_type: string;
  size_bytes: number;
  status: 'uploaded' | 'processing' | 'processed' | 'failed';
  metadata: Record<string, unknown>;
  processing_error?: string;
  created_at: string;
  updated_at: string;
}

export interface FileUploadResponse {
  id: string;
  filename: string;
  status: string;
  message?: string;
}

// -----------------------------------------------------------------------------
// Report Types
// -----------------------------------------------------------------------------

export interface Report {
  id: string;
  organization_id: string;
  user_id: string;
  title: string;
  content?: string;
  status: 'draft' | 'generating' | 'ready' | 'failed';
  metadata: Record<string, unknown>;
  schedule?: ReportSchedule;
  recipients: string[];
  created_at: string;
  updated_at: string;
  completed_at?: string;
}

export interface ReportSchedule {
  frequency: 'daily' | 'weekly' | 'monthly' | 'cron';
  cron_expression?: string;
  timezone: string;
  next_run_at?: string;
  enabled: boolean;
}

export interface ReportCreate {
  title: string;
  session_id?: string;
  template?: string;
}

export interface ReportUpdate {
  title?: string;
  content?: string;
  status?: string;
  schedule?: ReportSchedule;
  recipients?: string[];
}

// -----------------------------------------------------------------------------
// Dashboard Types
// -----------------------------------------------------------------------------

export interface DashboardSummary {
  organization_id: string;
  total_sessions: number;
  total_files: number;
  total_reports: number;
  total_users: number;
  total_queries: number;
  storage_used_bytes: number;
  storage_limit_bytes: number;
}

export interface KPIData {
  name: string;
  value: string | number;
  change: string;
  trend: 'up' | 'down' | 'neutral';
  sparkline: number[];
}

export interface RevenueDataPoint {
  date: string;
  actual: number;
  forecast?: number;
  lower_bound?: number;
  upper_bound?: number;
}

export interface SegmentDataPoint {
  name: string;
  value: number;
  percentage: number;
}

export interface ChurnDataPoint {
  period: string;
  tier: string;
  churn_rate: number;
  churned_count: number;
  total_count: number;
}

export interface FunnelDataPoint {
  stage: string;
  count: number;
  conversion_rate: number;
  dropoff_rate: number;
}

// -----------------------------------------------------------------------------
// Data Source / Connector Types
// -----------------------------------------------------------------------------

export interface DataSource {
  id: string;
  name: string;
  type: string;
  description: string;
  status: 'connected' | 'disconnected' | 'error' | 'syncing' | 'connecting';
  config: Record<string, unknown>;
  last_sync_at?: string;
  error_message?: string;
  icon?: string;
  color?: string;
}

export interface DataSourceCreate {
  name: string;
  type: string;
  config: Record<string, unknown>;
}

export interface DataSourceUpdate {
  name?: string;
  config?: Record<string, unknown>;
  enabled?: boolean;
  status?: 'connected' | 'disconnected' | 'error' | 'syncing' | 'connecting';
  last_sync_at?: string;
  error_message?: string;
}

export interface ConnectorMetadata {
  id: string;
  name: string;
  description: string;
  category: 'warehouse' | 'crm' | 'analytics' | 'erp' | 'bi';
  icon?: string;
  auth_type: 'oauth' | 'api_key' | 'basic' | 'certificate';
  config_schema: Record<string, unknown>;
  required_plan: string;
  status: 'available' | 'beta' | 'deprecated';
  documentation_url?: string;
}

// -----------------------------------------------------------------------------
// SQL Workspace Types
// -----------------------------------------------------------------------------

export interface SQLSchema {
  catalog: string;
  schemas: SchemaInfo[];
}

export interface SchemaInfo {
  name: string;
  tables: TableInfo[];
}

export interface TableInfo {
  name: string;
  columns: ColumnInfo[];
  row_count?: number;
}

export interface ColumnInfo {
  name: string;
  type: string;
  nullable: boolean;
  default?: string;
  comment?: string;
}

export interface SQLQueryHistory {
  id: string;
  query: string;
  status: 'success' | 'error' | 'running';
  rows_returned: number;
  execution_time_ms: number;
  error_message?: string;
  created_at: string;
}

export interface SQLResult {
  columns: string[];
  rows: Record<string, unknown>[];
  row_count: number;
  execution_time_ms: number;
  query_id: string;
}

export interface SQLExecuteRequest {
  query: string;
  limit?: number;
  dry_run?: boolean;
}

export interface SQLExplainRequest {
  query: string;
}

export interface SQLExplainResponse {
  plan: string;
  estimated_cost: number;
  estimated_rows: number;
}

// -----------------------------------------------------------------------------
// Insights Types
// -----------------------------------------------------------------------------

export interface Insight {
  id: string;
  title: string;
  description: string;
  severity: 'critical' | 'warning' | 'info' | 'positive';
  category: 'anomaly' | 'trend' | 'correlation' | 'recommendation' | 'alert';
  metadata: Record<string, unknown>;
  created_at: string;
  dismissed_at?: string;
  related_entities: InsightEntity[];
}

export interface InsightEntity {
  type: 'report' | 'dashboard' | 'metric' | 'data_source';
  id: string;
  name: string;
}

export interface InsightSummary {
  total: number;
  critical: number;
  warning: number;
  info: number;
  positive: number;
  by_category: Record<string, number>;
}

// -----------------------------------------------------------------------------
// Automation Types
// -----------------------------------------------------------------------------

export interface Automation {
  id: string;
  name: string;
  description: string;
  trigger: AutomationTrigger;
  action: AutomationAction;
  enabled: boolean;
  last_run_at?: string;
  next_run_at?: string;
  run_count: number;
  success_count: number;
  failure_count: number;
  created_at: string;
  updated_at: string;
}

export interface AutomationTrigger {
  type: 'schedule' | 'event' | 'webhook' | 'manual';
  config: Record<string, unknown>;
}

export interface AutomationAction {
  type: 'query' | 'report' | 'notification' | 'webhook' | 'script';
  config: Record<string, unknown>;
}

export interface AutomationCreate {
  name: string;
  description: string;
  trigger: AutomationTrigger;
  action: AutomationAction;
  enabled?: boolean;
}

export interface AutomationUpdate {
  name?: string;
  description?: string;
  trigger?: AutomationTrigger;
  action?: AutomationAction;
  enabled?: boolean;
}

// -----------------------------------------------------------------------------
// Scheduled Reports Types
// -----------------------------------------------------------------------------

export interface ScheduledReport {
  id: string;
  name: string;
  report_id: string;
  schedule: ReportSchedule;
  recipients: string[];
  format: 'pdf' | 'excel' | 'csv';
  enabled: boolean;
  last_generated_at?: string;
  next_generation_at?: string;
  created_at: string;
}

export interface ScheduledReportCreate {
  name: string;
  report_id: string;
  schedule: ReportSchedule;
  recipients: string[];
  format: 'pdf' | 'excel' | 'csv';
  enabled?: boolean;
}

// -----------------------------------------------------------------------------
// Team / User Management Types
// -----------------------------------------------------------------------------

export interface TeamMember {
  id: string;
  email: string;
  full_name: string;
  role: 'owner' | 'admin' | 'editor' | 'viewer';
  status: 'active' | 'invited' | 'suspended';
  avatar_url?: string;
  last_active_at?: string;
  invited_at?: string;
  invited_by?: string;
}

export interface TeamInvite {
  email: string;
  role: 'admin' | 'editor' | 'viewer';
  message?: string;
}

export interface TeamMemberUpdate {
  role?: 'admin' | 'editor' | 'viewer';
  status?: 'active' | 'suspended';
}

// -----------------------------------------------------------------------------
// API Key Types
// -----------------------------------------------------------------------------

export interface ApiKey {
  id: string;
  name: string;
  key_preview: string; // First 8 chars + ...
  scopes: string[];
  last_used_at?: string;
  expires_at?: string;
  created_at: string;
  created_by: string;
}

export interface ApiKeyCreate {
  name: string;
  scopes: string[];
  expires_in_days?: number;
}

export interface ApiKeyCreateResponse {
  api_key: ApiKey;
  raw_key: string; // Only returned once on creation
}

// -----------------------------------------------------------------------------
// Integration Types
// -----------------------------------------------------------------------------

export interface Integration {
  id: string;
  name: string;
  category: string;
  description: string;
  status: 'connected' | 'disconnected' | 'error' | 'configured';
  config: Record<string, unknown>;
  connected_at?: string;
  last_sync_at?: string;
  icon?: string;
  color?: string;
}

export interface IntegrationConfig {
  connector_id: string;
  config: Record<string, unknown>;
}

// -----------------------------------------------------------------------------
// Settings Types
// -----------------------------------------------------------------------------

export interface UserProfile {
  id: string;
  email: string;
  full_name: string;
  avatar_url?: string;
  timezone: string;
  locale: string;
  preferences: Record<string, unknown>;
}

export interface WorkspaceSettings {
  organization_id: string;
  name: string;
  slug: string;
  timezone: string;
  locale: string;
  branding: BrandingSettings;
  retention_policy: RetentionPolicy;
  allow_member_invites?: boolean;
}

export interface BillingSettings {
  plan: string;
  status?: string;
  renewal?: string;
  billing_cycle?: string;
  seats?: number;
  used_seats?: number;
  monthly_price_usd?: number;
  yearly_price_usd?: number;
  payment_method?: string;
  usage?: {
    ai_queries?: string | number;
    storage?: string;
    [key: string]: unknown;
  };
}

export interface BrandingSettings {
  logo_url?: string;
  favicon_url?: string;
  primary_color: string;
  secondary_color: string;
  company_name?: string;
  custom_css?: string;
}

export interface RetentionPolicy {
  chat_messages_days: number;
  reports_days: number;
  files_days: number;
  audit_logs_days: number;
  analytics_days: number;
}

export interface NotificationSettings {
  email_enabled: boolean;
  push_enabled: boolean;
  slack_enabled: boolean;
  webhook_enabled: boolean;
  preferences: Record<string, boolean>;
}

export interface SecuritySettings {
  require_mfa: boolean;
  session_timeout_minutes: number;
  password_min_length: number;
  password_require_special: boolean;
  allowed_ip_ranges: string[];
  sso_enabled: boolean;
  sso_provider?: string;
  sso_config?: Record<string, unknown>;
}

// -----------------------------------------------------------------------------
// Platform / Licensing Types
// -----------------------------------------------------------------------------

export interface PlanSchema {
  tier: 'trial' | 'starter' | 'professional' | 'enterprise';
  name: string;
  description: string;
  monthly_price_usd?: number;
  yearly_price_usd?: number;
  capabilities: string[];
  limits: Record<string, number>;
  features: Record<string, boolean>;
}

export interface CapabilitySchema {
  id: string;
  name: string;
  description: string;
  category: string;
  minimum_plan: string;
  enabled: boolean;
  dependencies: string[];
  metadata: Record<string, unknown>;
}

export interface CapabilityResolution {
  capability_id: string;
  available: boolean;
  reason?: string;
  required_plan?: string;
  current_plan?: string;
  missing_dependencies: string[];
}

export interface LicenseInfo {
  organization_id: string;
  plan: string;
  status: 'active' | 'trial' | 'expired' | 'grace_period' | 'suspended' | 'cancelled';
  trial_ends_at?: string;
  subscription_ends_at?: string;
  grace_period_ends_at?: string;
  billing_cycle: string;
  seats: number;
  used_seats: number;
  is_active: boolean;
  is_trial: boolean;
  is_expired: boolean;
  days_remaining?: number;
  effective_plan: string;
  metadata: Record<string, unknown>;
}

export interface LicenseUpdateRequest {
  plan: 'starter' | 'professional' | 'enterprise';
  billing_cycle?: 'monthly' | 'yearly';
  seats?: number;
}

export interface OrganizationSettings {
  organization_id: string;
  plan: string;
  enabled_capabilities: string[];
  disabled_capabilities: string[];
  ai_provider_preferences: AIProviderPreferences;
  default_llm_provider?: string;
  default_llm_model?: string;
  memory_backend: string;
  preferred_connectors: string[];
  security_settings: SecuritySettings;
  branding: BrandingSettings;
  timezone: string;
  locale: string;
  retention_policy: RetentionPolicy;
}

export interface AIProviderPreferences {
  preferred_providers: string[];
  fallback_providers: string[];
  model_preferences: Record<string, string>;
}

export interface OrganizationSettingsUpdate {
  enabled_capabilities?: string[];
  disabled_capabilities?: string[];
  ai_provider_preferences?: AIProviderPreferences;
  default_llm_provider?: string;
  default_llm_model?: string;
  memory_backend?: string;
  preferred_connectors?: string[];
  security_settings?: SecuritySettings;
  branding?: BrandingSettings;
  timezone?: string;
  locale?: string;
  retention_policy?: RetentionPolicy;
}

export interface QuotaInfo {
  plan: string;
  limits: Record<string, number>;
  current_usage: Record<string, number>;
}

export interface QuotaCheckRequest {
  limit_name: string;
  current_usage: number;
}

export interface QuotaCheckResponse {
  limit_name: string;
  limit_value: number | null;
  current_usage: number;
  within_limit: boolean;
  remaining: number | null;
}

// -----------------------------------------------------------------------------
// Tool Registry Types
// -----------------------------------------------------------------------------

export interface ToolInfo {
  name: string;
  description: string;
  enabled: boolean;
}

export interface ToolMetadata {
  tool_id: string;
  name: string;
  description: string;
  category: string;
  version: string;
  permissions: {
    allowed_roles: string[];
    denied_roles: string[];
    min_billing_tier: string;
    org_scope: string;
  };
  timeout: number;
  retry_limit: number;
  capabilities: string[];
  input_schema: Record<string, unknown>;
  output_schema: Record<string, unknown>;
}

export interface ToolHealth {
  tool_id: string;
  status: 'healthy' | 'degraded' | 'unavailable';
  last_checked: string;
  latency_ms?: number;
  error?: string;
}

// -----------------------------------------------------------------------------
// Python Engine / Analytics Types
// -----------------------------------------------------------------------------

export interface AnalysisRequest {
  analysis_type: 'profiling' | 'statistics' | 'correlation' | 'regression' | 'forecasting' | 'clustering' | 'anomaly_detection' | 'time_series' | 'hypothesis_testing' | 'feature_engineering' | 'recommendation';
  data_source: {
    type: 'file' | 'query' | 'table';
    identifier: string;
    config?: Record<string, unknown>;
  };
  parameters: Record<string, unknown>;
}

export interface AnalysisResult {
  success: boolean;
  data: Record<string, unknown>;
  charts: ChartData[];
  executive_summary: string;
  technical_summary: string;
  next_suggested_analyses: string[];
  warnings: string[];
  execution_time_ms: number;
}

export interface ChartData {
  type: 'bar' | 'line' | 'area' | 'scatter' | 'heatmap' | 'funnel' | 'pie' | 'table';
  title: string;
  data: Record<string, unknown>[];
  config: Record<string, unknown>;
}

// -----------------------------------------------------------------------------
// WebSocket / Streaming Types (for future real-time features)
// -----------------------------------------------------------------------------

export interface ChatStreamEvent {
  type: 'token' | 'step' | 'tool_call' | 'tool_result' | 'done' | 'error';
  payload: Record<string, unknown>;
  timestamp: string;
}

export interface AgentStepEvent {
  step: string;
  status: 'pending' | 'running' | 'completed' | 'failed';
  message: string;
  metadata?: Record<string, unknown>;
}

// -----------------------------------------------------------------------------
// Query Keys for React Query
// -----------------------------------------------------------------------------

export const queryKeys = {
  // Auth
  auth: {
    me: ['auth', 'me'] as const,
  },

  // Organization
  org: {
    current: ['org', 'current'] as const,
    settings: ['org', 'settings'] as const,
  },

  // Chat
  chat: {
    sessions: (page?: number, pageSize?: number) => ['chat', 'sessions', { page, pageSize }] as const,
    session: (id: string) => ['chat', 'session', id] as const,
    messages: (sessionId: string) => ['chat', 'messages', sessionId] as const,
    tools: ['chat', 'tools'] as const,
  },

  // Files
  files: {
    list: (page?: number, pageSize?: number) => ['files', 'list', { page, pageSize }] as const,
    detail: (id: string) => ['files', 'detail', id] as const,
  },

  // Reports
  reports: {
    list: (page?: number, pageSize?: number, filters?: Record<string, unknown>) => ['reports', 'list', { page, pageSize, filters }] as const,
    detail: (id: string) => ['reports', 'detail', id] as const,
  },

  // Dashboard
  dashboard: {
    summary: ['dashboard', 'summary'] as const,
    kpis: ['dashboard', 'kpis'] as const,
    revenue: ['dashboard', 'revenue'] as const,
    segments: ['dashboard', 'segments'] as const,
    churn: ['dashboard', 'churn'] as const,
    funnel: ['dashboard', 'funnel'] as const,
  },

  // Data Sources
  dataSources: {
    list: ['dataSources', 'list'] as const,
    connectors: ['dataSources', 'connectors'] as const,
    detail: (id: string) => ['dataSources', 'detail', id] as const,
  },

  // SQL
  sql: {
    schema: ['sql', 'schema'] as const,
    history: ['sql', 'history'] as const,
  },

  // Insights
  insights: {
    list: ['insights', 'list'] as const,
    summary: ['insights', 'summary'] as const,
    detail: (id: string) => ['insights', 'detail', id] as const,
  },

  // Automations
  automations: {
    list: ['automations', 'list'] as const,
    detail: (id: string) => ['automations', 'detail', id] as const,
  },

  // Scheduled Reports
  scheduledReports: {
    list: ['scheduledReports', 'list'] as const,
    detail: (id: string) => ['scheduledReports', 'detail', id] as const,
  },

  // Team
  team: {
    members: ['team', 'members'] as const,
    detail: (id: string) => ['team', 'detail', id] as const,
  },

  // API Keys
  apiKeys: {
    list: ['apiKeys', 'list'] as const,
  },

  // Integrations
  integrations: {
    list: ['integrations', 'list'] as const,
    detail: (id: string) => ['integrations', 'detail', id] as const,
  },

  // Platform
  platform: {
    plans: ['platform', 'plans'] as const,
    capabilities: ['platform', 'capabilities'] as const,
    license: ['platform', 'license'] as const,
    quota: ['platform', 'quota'] as const,
    connectors: ['platform', 'connectors'] as const,
    capability: (id: string) => ['platform', 'capability', id] as const,
  },

  // Settings
  settings: {
    profile: ['settings', 'profile'] as const,
    workspace: ['settings', 'workspace'] as const,
    notifications: ['settings', 'notifications'] as const,
    theme: ['settings', 'theme'] as const,
    billing: ['settings', 'billing'] as const,
    security: ['settings', 'security'] as const,
  },
} as const;