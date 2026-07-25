// @/types/domain/index.ts
export interface Organization {
  id: string;
  name: string;
  slug: string;
  description: string | null;
  logo_url: string | null;
  settings: Record<string, unknown>;
  created_at: string;
  updated_at: string;
  owner_id: string;
  members_count: number;
}

export interface OrganizationMember {
  id: string;
  organization_id: string;
  user_id: string;
  role: 'owner' | 'admin' | 'member' | 'viewer';
  status: 'active' | 'pending' | 'invited';
  joined_at: string;
  user: {
    id: string;
    email: string;
    full_name: string | null;
    avatar_url: string | null;
  };
}

export interface Team {
  id: string;
  organization_id: string;
  name: string;
  slug: string;
  description: string | null;
  avatar_url: string | null;
  settings: Record<string, unknown>;
  created_at: string;
  updated_at: string;
}

export interface TeamMember {
  id: string;
  team_id: string;
  user_id: string;
  role: 'lead' | 'member' | 'viewer';
  joined_at: string;
  created_at: string;
}

export interface Subscription {
  id: string;
  organization_id: string;
  plan_id: string;
  status: 'active' | 'canceled' | 'past_due' | 'trialing' | 'incomplete';
  current_period_start: string;
  current_period_end: string;
  cancel_at_period_end: boolean;
  trial_start: string | null;
  trial_end: string | null;
  created_at: string;
  updated_at: string;
}

export interface Plan {
  id: string;
  name: string;
  slug: string;
  description: string | null;
  price_monthly: number;
  price_yearly: number;
  currency: string;
  features: Record<string, unknown>;
  limits: Record<string, unknown>;
  is_active: boolean;
  sort_order: number;
  created_at: string;
  updated_at: string;
}

export interface License {
  id: string;
  organization_id: string;
  plan_id: string;
  key: string;
  status: 'active' | 'expired' | 'revoked' | 'trial';
  seats_total: number;
  seats_used: number;
  expires_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface Capability {
  id: string;
  name: string;
  slug: string;
  description: string | null;
  category: string;
  is_enabled: boolean;
  config_schema: Record<string, unknown>;
  created_at: string;
  updated_at: string;
}

export interface OrganizationCapability {
  id: string;
  organization_id: string;
  capability_id: string;
  is_enabled: boolean;
  config: Record<string, unknown>;
  created_at: string;
  updated_at: string;
}

export interface Invitation {
  id: string;
  organization_id: string;
  email: string;
  role: 'admin' | 'member' | 'viewer';
  invited_by: string;
  token: string;
  expires_at: string;
  accepted_at: string | null;
  created_at: string;
}

export interface AuditLog {
  id: string;
  organization_id: string;
  user_id: string | null;
  action: string;
  resource_type: string;
  resource_id: string | null;
  metadata: Record<string, unknown>;
  ip_address: string | null;
  user_agent: string | null;
  created_at: string;
}

// Feature-specific types
export interface Conversation {
  id: string;
  organization_id: string;
  user_id: string;
  title: string;
  status: 'active' | 'archived' | 'deleted';
  metadata: Record<string, unknown>;
  created_at: string;
  updated_at: string;
  messages_count: number;
  last_message_at: string | null;
}

export interface Message {
  id: string;
  conversation_id: string;
  role: 'user' | 'assistant' | 'system';
  content: string;
  metadata: Record<string, unknown>;
  created_at: string;
}

export interface SQLWorkspace {
  id: string;
  organization_id: string;
  name: string;
  description: string | null;
  connection_id: string | null;
  created_by: string;
  created_at: string;
  updated_at: string;
}

export interface SQLQuery {
  id: string;
  workspace_id: string;
  name: string;
  query: string;
  description: string | null;
  created_by: string;
  created_at: string;
  updated_at: string;
}

export interface SQLQueryResult {
  id: string;
  query_id: string;
  status: 'pending' | 'running' | 'success' | 'error';
  columns: string[];
  rows: unknown[][];
  row_count: number;
  execution_time_ms: number;
  error_message: string | null;
  created_at: string;
  completed_at: string | null;
}

export interface PythonWorkspace {
  id: string;
  organization_id: string;
  name: string;
  description: string | null;
  created_by: string;
  created_at: string;
  updated_at: string;
}

export interface Notebook {
  id: string;
  workspace_id: string;
  name: string;
  cells: NotebookCell[];
  created_by: string;
  created_at: string;
  updated_at: string;
}

export interface NotebookCell {
  id: string;
  type: 'code' | 'markdown';
  content: string;
  output: unknown | null;
  execution_count: number | null;
}

export interface NotebookExecution {
  id: string;
  notebook_id: string;
  cell_id: string;
  status: 'pending' | 'running' | 'success' | 'error';
  output: unknown | null;
  error_message: string | null;
  execution_time_ms: number;
  created_at: string;
  completed_at: string | null;
}

export interface Dashboard {
  id: string;
  organization_id: string;
  name: string;
  description: string | null;
  layout: Record<string, unknown>;
  is_public: boolean;
  created_by: string;
  created_at: string;
  updated_at: string;
}

export interface Widget {
  id: string;
  dashboard_id: string;
  type: 'chart' | 'metric' | 'table' | 'text' | 'iframe';
  title: string;
  config: Record<string, unknown>;
  position: { x: number; y: number; w: number; h: number };
  created_at: string;
  updated_at: string;
}

export interface Report {
  id: string;
  organization_id: string;
  name: string;
  description: string | null;
  template: string;
  schedule: string | null;
  format: 'pdf' | 'html' | 'csv' | 'xlsx';
  created_by: string;
  created_at: string;
  updated_at: string;
}

export interface ReportExecution {
  id: string;
  report_id: string;
  status: 'pending' | 'running' | 'success' | 'error';
  file_url: string | null;
  error_message: string | null;
  created_at: string;
  completed_at: string | null;
}

export interface File {
  id: string;
  organization_id: string;
  folder_id: string | null;
  name: string;
  path: string;
  mime_type: string;
  size: number;
  checksum: string;
  uploaded_by: string;
  created_at: string;
  updated_at: string;
}

export interface Folder {
  id: string;
  organization_id: string;
  parent_id: string | null;
  name: string;
  path: string;
  created_by: string;
  created_at: string;
  updated_at: string;
}