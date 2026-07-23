import {
  Brain,
  BarChart3,
  Database,
  LayoutDashboard,
  FileText,
  TrendingUp,
  PieChart,
  ShieldAlert,
  type LucideIcon,
} from 'lucide-react';

export interface Feature {
  icon: LucideIcon;
  title: string;
  description: string;
}

export const features: Feature[] = [
  {
    icon: Brain,
    title: 'AI Reasoning',
    description:
      'Multi-step reasoning engine that breaks down complex questions, validates assumptions, and explains every conclusion.',
  },
  {
    icon: BarChart3,
    title: 'Business Intelligence',
    description:
      'Transform raw data into actionable business metrics with automated KPI tracking and trend analysis.',
  },
  {
    icon: Database,
    title: 'SQL Analysis',
    description:
      'AI writes, runs, and optimizes SQL queries automatically. Review, edit, and understand every query it generates.',
  },
  {
    icon: LayoutDashboard,
    title: 'Dashboard Generation',
    description:
      'Ask for a dashboard in plain English and get a fully interactive, shareable dashboard in seconds.',
  },
  {
    icon: FileText,
    title: 'Executive Reports',
    description:
      'Generate board-ready reports with narrative summaries, key findings, and recommended actions.',
  },
  {
    icon: TrendingUp,
    title: 'Forecasting',
    description:
      'Predict revenue, churn, and demand with ML-powered forecasting models and confidence intervals.',
  },
  {
    icon: PieChart,
    title: 'Data Visualization',
    description:
      'Beautiful, interactive charts that adapt to your data — bar, line, area, scatter, heatmap, and more.',
  },
  {
    icon: ShieldAlert,
    title: 'Anomaly Detection',
    description:
      'Automatically surface unusual patterns and outliers in your data before they become problems.',
  },
];

export interface Step {
  number: string;
  title: string;
  description: string;
}

export const steps: Step[] = [
  {
    number: '01',
    title: 'Connect Your Data',
    description:
      'Link PostgreSQL, MySQL, Snowflake, BigQuery, or upload CSV files. Lumina securely connects in minutes.',
  },
  {
    number: '02',
    title: 'Ask in Plain English',
    description:
      'Type your question naturally. No SQL needed. Lumina understands business context and intent.',
  },
  {
    number: '03',
    title: 'AI Analyzes & Reasons',
    description:
      'Lumina plans, writes SQL, runs queries, analyzes results, and validates findings with multi-step reasoning.',
  },
  {
    number: '04',
    title: 'Get Insights & Actions',
    description:
      'Receive visualizations, explanations, and recommended next steps. Export to reports or dashboards instantly.',
  },
];

export interface Testimonial {
  quote: string;
  name: string;
  role: string;
  company: string;
  avatar: string;
}

export const testimonials: Testimonial[] = [
  {
    quote:
      'Lumina replaced an entire analytics team for us. We ask questions in Slack and get board-ready insights in minutes. It is like having a senior data analyst on call 24/7.',
    name: 'Sarah Chen',
    role: 'VP of Operations',
    company: 'Northwind Commerce',
    avatar: 'https://images.pexels.com/photos/774909/pexels-photo-774909.jpeg?auto=compress&cs=tinysrgb&w=200',
  },
  {
    quote:
      'The AI reasoning is genuinely impressive. It does not just run queries — it explains why numbers changed and what we should do about it. Our executive team trusts it completely.',
    name: 'Marcus Reid',
    role: 'Chief Financial Officer',
    company: 'Helix Manufacturing',
    avatar: 'https://images.pexels.com/photos/220457/pexels-photo-220457.jpeg?auto=compress&cs=tinysrgb&w=200',
  },
  {
    quote:
      'We went from waiting weeks for analyst bandwidth to getting answers in seconds. The forecasting alone paid for the platform in a single quarter.',
    name: 'Priya Nair',
    role: 'Head of Growth',
    company: 'Lattice Labs',
    avatar: 'https://images.pexels.com/photos/1239291/pexels-photo-1239291.jpeg?auto=compress&cs=tinysrgb&w=200',
  },
  {
    quote:
      'The anomaly detection caught a data pipeline issue before it corrupted our monthly report. That single alert saved us from a board-level embarrassment.',
    name: 'David Okafor',
    role: 'Director of Data Engineering',
    company: 'Vertex Logistics',
    avatar: 'https://images.pexels.com/photos/614810/pexels-photo-614810.jpeg?auto=compress&cs=tinysrgb&w=200',
  },
  {
    quote:
      'Our PMs now self-serve their own analytics. Lumina writes better SQL than half my team, and it explains its reasoning so non-technical stakeholders actually trust the numbers.',
    name: 'Elena Vasquez',
    role: 'VP of Product',
    company: 'Cobalt Software',
    avatar: 'https://images.pexels.com/photos/733872/pexels-photo-733872.jpeg?auto=compress&cs=tinysrgb&w=200',
  },
  {
    quote:
      'The dashboard generation is magic. I typed "show me Q3 retention by segment" and got a fully interactive dashboard I could share with the board.',
    name: 'James Park',
    role: 'Chief Revenue Officer',
    company: 'Aurora Health',
    avatar: 'https://images.pexels.com/photos/1043471/pexels-photo-1043471.jpeg?auto=compress&cs=tinysrgb&w=200',
  },
];

export interface Plan {
  name: string;
  price: string;
  period: string;
  description: string;
  features: string[];
  cta: string;
  highlighted?: boolean;
}

export const plans: Plan[] = [
  {
    name: 'Starter',
    price: '$49',
    period: '/month',
    description: 'For small teams getting started with AI analytics.',
    features: [
      'Up to 3 data sources',
      '500 AI queries per month',
      '5 team members',
      'Basic dashboards',
      'CSV & Excel upload',
      'Email support',
    ],
    cta: 'Start Free Trial',
  },
  {
    name: 'Growth',
    price: '$199',
    period: '/month',
    description: 'For growing teams that need deeper analysis.',
    features: [
      'Up to 10 data sources',
      'Unlimited AI queries',
      '25 team members',
      'Advanced dashboards & reports',
      'Forecasting & anomaly detection',
      'Scheduled reports',
      'Priority support',
    ],
    cta: 'Start Free Trial',
    highlighted: true,
  },
  {
    name: 'Enterprise',
    price: 'Custom',
    period: '',
    description: 'For organizations with advanced security needs.',
    features: [
      'Unlimited data sources',
      'Unlimited AI queries',
      'Unlimited team members',
      'Custom AI models',
      'SSO & SAML',
      'Audit logs & compliance',
      'Dedicated success manager',
      'SLA guarantee',
    ],
    cta: 'Contact Sales',
  },
];

export interface FAQItem {
  question: string;
  answer: string;
}

export const faqs: FAQItem[] = [
  {
    question: 'How does Lumina connect to my data sources?',
    answer:
      'Lumina integrates with PostgreSQL, MySQL, SQL Server, Snowflake, BigQuery, Amazon Redshift, and REST APIs through secure, encrypted connections. You can also upload CSV, Excel, PDF, and JSON files directly. Setup takes minutes and we never store your raw data.',
  },
  {
    question: 'Is my data secure?',
    answer:
      'Yes. All connections are encrypted in transit and at rest. We are SOC 2 Type II compliant and offer SSO, role-based access control, and audit logs on Enterprise plans. Your data never trains our models and is never shared with third parties.',
  },
  {
    question: 'Do I need to know SQL to use Lumina?',
    answer:
      'No. You ask questions in plain English and Lumina writes, runs, and explains the SQL for you. However, if you are technical, you can review and edit every query Lumina generates in the SQL Workspace.',
  },
  {
    question: 'How accurate is the AI analysis?',
    answer:
      'Lumina uses multi-step reasoning to validate every analysis. It plans, writes SQL, runs queries, cross-checks results, and explains its conclusions. You can always review the underlying queries and raw data for full transparency.',
  },
  {
    question: 'Can I customize the dashboards and reports?',
    answer:
      'Absolutely. Every dashboard and report is fully editable. You can add or remove charts, change visualizations, add narrative sections, and export to PDF, Excel, or share via secure links.',
  },
  {
    question: 'What is included in the free trial?',
    answer:
      'The 14-day free trial includes full access to all Growth plan features — unlimited AI queries, all data source connections, dashboards, reports, forecasting, and anomaly detection. No credit card required.',
  },
  {
    question: 'Can Lumina handle large datasets?',
    answer:
      'Yes. Lumina pushes query execution to your data warehouse, so it can handle datasets of any size that your underlying database supports. We optimize queries automatically for performance.',
  },
  {
    question: 'Can I cancel anytime?',
    answer:
      'Yes. You can upgrade, downgrade, or cancel your plan at any time from the billing settings. Changes take effect at the next billing cycle.',
  },
];

export interface NavItem {
  label: string;
  href: string;
}

export const navLinks: NavItem[] = [
  { label: 'Features', href: '/#features' },
  { label: 'How it Works', href: '/#how-it-works' },
  { label: 'Pricing', href: '/#pricing' },
  { label: 'FAQ', href: '/#faq' },
];

export interface DataSource {
  name: string;
  description: string;
  status: 'connected' | 'disconnected' | 'error';
  icon: string;
  color: string;
}

export const dataSources: DataSource[] = [
  { name: 'PostgreSQL', description: 'Connect to your PostgreSQL database', status: 'connected', icon: '🐘', color: 'blue' },
  { name: 'MySQL', description: 'Connect to your MySQL database', status: 'disconnected', icon: '🐬', color: 'amber' },
  { name: 'SQL Server', description: 'Connect to Microsoft SQL Server', status: 'disconnected', icon: '🟦', color: 'red' },
  { name: 'Snowflake', description: 'Connect to Snowflake warehouse', status: 'connected', icon: '❄️', color: 'sky' },
  { name: 'BigQuery', description: 'Connect to Google BigQuery', status: 'disconnected', icon: '📊', color: 'orange' },
  { name: 'Amazon Redshift', description: 'Connect to AWS Redshift', status: 'error', icon: '🔴', color: 'rose' },
  { name: 'CSV', description: 'Upload CSV files', status: 'connected', icon: '📄', color: 'emerald' },
  { name: 'Excel', description: 'Upload Excel spreadsheets', status: 'disconnected', icon: '📗', color: 'green' },
  { name: 'REST API', description: 'Connect to any REST API endpoint', status: 'disconnected', icon: '🔌', color: 'violet' },
];

export const chatMessages = [
  {
    role: 'user' as const,
    content: 'Why did revenue decrease this month compared to last month?',
  },
  {
    role: 'assistant' as const,
    content: `Revenue decreased **12.4%** in the current month, from $1,284,500 to $1,125,200. Here is the breakdown:

### Root Cause Analysis

1. **Enterprise tier churn** — 3 enterprise accounts (representing $89,000 MRR) did not renew. Two cited budget cuts, one moved to a competitor.

2. **Seasonal dip** — Historical data shows a 6-8% revenue dip in this month every year. Adjusting for seasonality, the real decline is closer to **5-6%**.

3. **Lower conversion in mid-tier** — Free-to-paid conversion dropped from 4.2% to 3.1%, reducing new MRR by approximately $34,000.

### Recommended Actions

- **Win-back campaign** for the 2 churned enterprise accounts that cited budget — offer a flexible payment plan.
- **Investigate the mid-tier funnel** — the conversion drop started after the pricing page redesign on the 8th.
- **Forecast recovery** — based on historical patterns, expect revenue to rebound 8-10% next month without intervention.

Would you like me to create a dashboard tracking these metrics or generate a board report?`,
  },
  {
    role: 'user' as const,
    content: 'Create a dashboard tracking these metrics.',
  },
  {
    role: 'assistant' as const,
    content: `I have created a dashboard called **"Revenue Health Monitor"** with the following widgets:

- **Revenue trend** (6-month line chart) with seasonal baseline overlay
- **Churn by tier** (stacked bar chart) — highlighting the enterprise churn spike
- **Conversion funnel** (funnel chart) — showing the mid-tier drop-off
- **Top 5 at-risk accounts** (table) — flagged by anomaly detection
- **Revenue forecast** (area chart with confidence interval) — projecting next 3 months

The dashboard is live and updating in real-time. You can access it in the **Dashboards** tab or share it with your team.`,
  },
];

export const suggestedPrompts = [
  'Why did revenue decrease this month?',
  'Forecast next quarter sales.',
  'Compare Q1 vs Q2.',
  'Detect anomalies.',
  'Generate board report.',
  'Create dashboard.',
];

export const analysisSteps = [
  { label: 'Thinking', description: 'Understanding your question and context' },
  { label: 'Planning', description: 'Designing the analysis approach' },
  { label: 'Running SQL', description: 'Querying your data sources' },
  { label: 'Analyzing', description: 'Processing and validating results' },
  { label: 'Generating Charts', description: 'Creating visualizations' },
  { label: 'Writing Report', description: 'Summarizing findings and recommendations' },
  { label: 'Completed', description: 'Analysis ready for review' },
];

export const kpiData = [
  { name: 'Revenue', value: '$1.13M', change: '-12.4%', trend: 'down' as const, sparkline: [40, 42, 45, 43, 38, 35, 33] },
  { name: 'Customers', value: '8,247', change: '+3.2%', trend: 'up' as const, sparkline: [30, 32, 35, 36, 38, 39, 40] },
  { name: 'Retention', value: '94.7%', change: '+0.8%', trend: 'up' as const, sparkline: [88, 89, 90, 91, 92, 93, 94] },
  { name: 'Churn', value: '5.3%', change: '+1.1%', trend: 'down' as const, sparkline: [4, 4.2, 4.5, 4.8, 5, 5.1, 5.3] },
  { name: 'Growth', value: '+18.6%', change: '+2.3%', trend: 'up' as const, sparkline: [10, 12, 14, 15, 17, 18, 19] },
  { name: 'Forecast', value: '$1.32M', change: '+17.1%', trend: 'up' as const, sparkline: [33, 35, 37, 40, 43, 45, 48] },
];

export const revenueData = [
  { month: 'Jan', actual: 980, forecast: null },
  { month: 'Feb', actual: 1050, forecast: null },
  { month: 'Mar', actual: 1120, forecast: null },
  { month: 'Apr', actual: 1180, forecast: null },
  { month: 'May', actual: 1240, forecast: null },
  { month: 'Jun', actual: 1285, forecast: null },
  { month: 'Jul', actual: 1125, forecast: 1125 },
  { month: 'Aug', actual: null, forecast: 1190 },
  { month: 'Sep', actual: null, forecast: 1260 },
  { month: 'Oct', actual: null, forecast: 1320 },
];

export const segmentData = [
  { name: 'Enterprise', value: 45, color: 'hsl(243, 75%, 59%)' },
  { name: 'Mid-Market', value: 30, color: 'hsl(152, 76%, 40%)' },
  { name: 'SMB', value: 15, color: 'hsl(197, 37%, 50%)' },
  { name: 'Startup', value: 10, color: 'hsl(43, 74%, 66%)' },
];

export const churnData = [
  { month: 'Jan', enterprise: 2, midMarket: 3, smb: 5 },
  { month: 'Feb', enterprise: 1, midMarket: 4, smb: 4 },
  { month: 'Mar', enterprise: 3, midMarket: 2, smb: 6 },
  { month: 'Apr', enterprise: 2, midMarket: 3, smb: 3 },
  { month: 'May', enterprise: 1, midMarket: 2, smb: 4 },
  { month: 'Jun', enterprise: 8, midMarket: 3, smb: 4 },
  { month: 'Jul', enterprise: 7, midMarket: 4, smb: 5 },
];

export const funnelData = [
  { stage: 'Visitors', value: 45000, percentage: 100 },
  { stage: 'Sign-ups', value: 8200, percentage: 18.2 },
  { stage: 'Activated', value: 5100, percentage: 11.3 },
  { stage: 'Trials', value: 2800, percentage: 6.2 },
  { stage: 'Paid', value: 1150, percentage: 2.6 },
];

export interface Report {
  id: string;
  title: string;
  type: 'Board Report' | 'Financial Report' | 'Operations Report' | 'Sales Report';
  date: string;
  author: string;
  status: 'Ready' | 'Generating' | 'Scheduled';
  size: string;
}

export const reports: Report[] = [
  { id: 'r1', title: 'Q3 2024 Board Report', type: 'Board Report', date: 'Oct 1, 2024', author: 'Lumina AI', status: 'Ready', size: '2.4 MB' },
  { id: 'r2', title: 'Monthly Financial Summary — September', type: 'Financial Report', date: 'Oct 1, 2024', author: 'Lumina AI', status: 'Ready', size: '1.8 MB' },
  { id: 'r3', title: 'Customer Retention Analysis', type: 'Operations Report', date: 'Sep 28, 2024', author: 'Sarah Chen', status: 'Ready', size: '3.1 MB' },
  { id: 'r4', title: 'Revenue Forecast — Q4 2024', type: 'Financial Report', date: 'Sep 25, 2024', author: 'Lumina AI', status: 'Ready', size: '1.2 MB' },
  { id: 'r5', title: 'Sales Pipeline Review', type: 'Sales Report', date: 'Sep 24, 2024', author: 'Marcus Reid', status: 'Ready', size: '2.0 MB' },
  { id: 'r6', title: 'Q4 2024 Board Report', type: 'Board Report', date: 'Scheduled Oct 15', author: 'Lumina AI', status: 'Scheduled', size: '—' },
  { id: 'r7', title: 'Anomaly Detection Summary', type: 'Operations Report', date: 'Sep 20, 2024', author: 'Lumina AI', status: 'Ready', size: '0.9 MB' },
  { id: 'r8', title: 'Annual Revenue Review', type: 'Financial Report', date: 'Generating', author: 'Lumina AI', status: 'Generating', size: '—' },
];

export interface UploadedFile {
  name: string;
  type: 'CSV' | 'Excel' | 'PDF' | 'JSON';
  size: string;
  status: 'Processed' | 'Processing' | 'Queued' | 'Error';
  date: string;
}

export const uploadedFiles: UploadedFile[] = [
  { name: 'sales_data_q3_2024.csv', type: 'CSV', size: '24.5 MB', status: 'Processed', date: '2 hours ago' },
  { name: 'customer_segments.xlsx', type: 'Excel', size: '8.2 MB', status: 'Processed', date: '5 hours ago' },
  { name: 'board_meeting_notes.pdf', type: 'PDF', size: '1.4 MB', status: 'Processed', date: '1 day ago' },
  { name: 'product_analytics.json', type: 'JSON', size: '12.8 MB', status: 'Processing', date: '12 minutes ago' },
  { name: 'marketing_spend_q3.csv', type: 'CSV', size: '3.2 MB', status: 'Queued', date: '3 minutes ago' },
  { name: 'employee_data.xlsx', type: 'Excel', size: '5.6 MB', status: 'Error', date: '1 hour ago' },
];

export const sqlSchema = [
  {
    name: 'public',
    tables: [
      { name: 'customers', columns: ['id', 'email', 'company', 'tier', 'created_at', 'mrr'] },
      { name: 'subscriptions', columns: ['id', 'customer_id', 'plan', 'status', 'started_at', 'ended_at'] },
      { name: 'revenue', columns: ['id', 'date', 'amount', 'source', 'category'] },
      { name: 'churn_events', columns: ['id', 'customer_id', 'reason', 'churned_at'] },
    ],
  },
  {
    name: 'analytics',
    tables: [
      { name: 'events', columns: ['id', 'user_id', 'event_type', 'timestamp'] },
      { name: 'sessions', columns: ['id', 'user_id', 'duration', 'started_at'] },
      { name: 'funnel_steps', columns: ['id', 'session_id', 'step', 'completed'] },
    ],
  },
];

export const sqlQueryHistory = [
  { id: 1, query: 'SELECT SUM(amount) FROM revenue WHERE date >= $1 AND date < $2', duration: '124ms', time: '2 min ago' },
  { id: 2, query: 'SELECT tier, COUNT(*) FROM customers GROUP BY tier ORDER BY COUNT(*) DESC', duration: '89ms', time: '15 min ago' },
  { id: 3, query: 'SELECT customer_id, SUM(amount) as total FROM revenue GROUP BY customer_id HAVING SUM(amount) > 10000 ORDER BY total DESC LIMIT 20', duration: '312ms', time: '1 hour ago' },
  { id: 4, query: 'SELECT date_trunc(\'month\', date) as month, SUM(amount) FROM revenue GROUP BY month ORDER BY month', duration: '201ms', time: '3 hours ago' },
];

export const sqlResults = [
  { month: '2024-07', revenue: 1125430, customers: 8247, arpu: 136.4, churn: 5.3 },
  { month: '2024-06', revenue: 1284500, customers: 7998, arpu: 160.6, churn: 4.2 },
  { month: '2024-05', revenue: 1240200, customers: 7692, arpu: 161.2, churn: 3.9 },
  { month: '2024-04', revenue: 1180300, customers: 7401, arpu: 159.5, churn: 4.1 },
  { month: '2024-03', revenue: 1120800, customers: 7105, arpu: 157.7, churn: 4.5 },
  { month: '2024-02', revenue: 1050200, customers: 6812, arpu: 154.2, churn: 4.8 },
  { month: '2024-01', revenue: 980500, customers: 6543, arpu: 149.9, churn: 5.1 },
];

export const sidebarNavItems = [
  { label: 'Chat', href: '/app/chat', icon: 'MessageSquare' },
  { label: 'Dashboards', href: '/app/dashboards', icon: 'LayoutDashboard' },
  { label: 'Reports', href: '/app/reports', icon: 'FileText' },
  { label: 'Data Sources', href: '/app/data-sources', icon: 'Database' },
  { label: 'Files', href: '/app/files', icon: 'FolderOpen' },
  { label: 'SQL Workspace', href: '/app/sql', icon: 'Terminal' },
  { label: 'Insights', href: '/app/insights', icon: 'Lightbulb' },
  { label: 'Automations', href: '/app/automations', icon: 'Workflow' },
  { label: 'Scheduled Reports', href: '/app/scheduled', icon: 'CalendarClock' },
  { label: 'Team', href: '/app/team', icon: 'Users' },
  { label: 'API Keys', href: '/app/api-keys', icon: 'Key' },
  { label: 'Integrations', href: '/app/integrations', icon: 'Blocks' },
  { label: 'Settings', href: '/app/settings', icon: 'Settings' },
];

export const insights = [
  { title: 'Enterprise churn spike detected', description: '3 enterprise accounts churned this month, representing $89K MRR — 3x the historical average.', severity: 'critical', category: 'Churn', date: '2 hours ago' },
  { title: 'Mid-tier conversion drop', description: 'Free-to-paid conversion fell from 4.2% to 3.1% after the pricing page redesign on Oct 8.', severity: 'warning', category: 'Conversion', date: '5 hours ago' },
  { title: 'Seasonal revenue pattern confirmed', description: 'July revenue dip aligns with a 6-8% seasonal trend observed over the past 3 years.', severity: 'info', category: 'Revenue', date: '1 day ago' },
  { title: 'Forecast: Revenue rebound expected', description: 'Based on historical patterns, revenue is projected to recover 8-10% next month without intervention.', severity: 'positive', category: 'Forecast', date: '1 day ago' },
  { title: 'At-risk accounts identified', description: '5 accounts showing churn-risk signals: decreased usage, support tickets, and payment delays.', severity: 'warning', category: 'Churn', date: '2 days ago' },
  { title: 'ARPU trending upward', description: 'Average revenue per user increased 4.2% over the last quarter, driven by plan upgrades.', severity: 'positive', category: 'Revenue', date: '3 days ago' },
];

export const automations = [
  { name: 'Weekly Revenue Report', trigger: 'Every Monday at 9:00 AM', action: 'Generate and email revenue report', enabled: true },
  { name: 'Anomaly Alert', trigger: 'When anomaly detected', action: 'Send Slack notification to #data-alerts', enabled: true },
  { name: 'Monthly Board Report', trigger: '1st of every month', action: 'Generate board report and notify executives', enabled: true },
  { name: 'Churn Risk Monitor', trigger: 'Daily at 8:00 AM', action: 'Scan for at-risk accounts and create tasks', enabled: false },
  { name: 'Forecast Refresh', trigger: 'Every Friday at 5:00 PM', action: 'Update 3-month revenue forecast', enabled: true },
];

export const scheduledReports = [
  { title: 'Weekly Revenue Summary', schedule: 'Mondays at 9:00 AM', recipients: 5, nextRun: 'Oct 14, 2024', format: 'PDF' },
  { title: 'Monthly Board Report', schedule: '1st of every month', recipients: 12, nextRun: 'Nov 1, 2024', format: 'PDF' },
  { title: 'Daily Anomaly Digest', schedule: 'Daily at 8:00 AM', recipients: 3, nextRun: 'Oct 12, 2024', format: 'Email' },
  { title: 'Quarterly Financial Review', schedule: 'Jan, Apr, Jul, Oct', recipients: 8, nextRun: 'Jan 1, 2025', format: 'Excel' },
];

export const teamMembers = [
  { name: 'Sarah Chen', email: 'sarah@northwind.com', role: 'Admin', status: 'Active', avatar: 'https://images.pexels.com/photos/774909/pexels-photo-774909.jpeg?auto=compress&cs=tinysrgb&w=200' },
  { name: 'Marcus Reid', email: 'marcus@northwind.com', role: 'Editor', status: 'Active', avatar: 'https://images.pexels.com/photos/220457/pexels-photo-220457.jpeg?auto=compress&cs=tinysrgb&w=200' },
  { name: 'Priya Nair', email: 'priya@northwind.com', role: 'Editor', status: 'Active', avatar: 'https://images.pexels.com/photos/1239291/pexels-photo-1239291.jpeg?auto=compress&cs=tinysrgb&w=200' },
  { name: 'David Okafor', email: 'david@northwind.com', role: 'Viewer', status: 'Invited', avatar: 'https://images.pexels.com/photos/614810/pexels-photo-614810.jpeg?auto=compress&cs=tinysrgb&w=200' },
  { name: 'Elena Vasquez', email: 'elena@northwind.com', role: 'Viewer', status: 'Active', avatar: 'https://images.pexels.com/photos/733872/pexels-photo-733872.jpeg?auto=compress&cs=tinysrgb&w=200' },
];

export const integrations = [
  { name: 'Slack', description: 'Send insights and alerts to Slack channels', connected: true, icon: '💬', category: 'Communication' },
  { name: 'Google Sheets', description: 'Import and sync Google Sheets data', connected: true, icon: '📊', category: 'Data' },
  { name: 'Salesforce', description: 'Sync CRM data for deeper analysis', connected: false, icon: '☁️', category: 'CRM' },
  { name: 'HubSpot', description: 'Connect marketing and sales data', connected: false, icon: '🟠', category: 'CRM' },
  { name: 'Notion', description: 'Export reports to Notion pages', connected: true, icon: '📝', category: 'Productivity' },
  { name: 'Zapier', description: 'Connect to 5,000+ apps via Zapier', connected: false, icon: '⚡', category: 'Automation' },
  { name: 'Microsoft Teams', description: 'Share insights in Teams channels', connected: false, icon: '👥', category: 'Communication' },
  { name: 'Airtable', description: 'Sync Airtable bases as data sources', connected: false, icon: '🗂️', category: 'Data' },
];

export const apiKeys = [
  { name: 'Production API Key', key: 'lum_prod_••••••••••••3f9a', created: 'Aug 12, 2024', lastUsed: '2 minutes ago' },
  { name: 'Development Key', key: 'lum_dev_••••••••••••a1b2', created: 'Sep 3, 2024', lastUsed: '1 hour ago' },
  { name: 'Webhook Secret', key: 'lum_wh_••••••••••••7c4d', created: 'Sep 20, 2024', lastUsed: 'Never' },
];
