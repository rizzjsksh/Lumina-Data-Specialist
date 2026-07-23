'use client';

import * as React from 'react';
import {
  TrendingUp,
  TrendingDown,
  Download,
  Calendar,
  Building2,
  Globe,
  ChevronDown,
  RefreshCw,
} from 'lucide-react';
import {
  AreaChart,
  Area,
  BarChart,
  Bar,
  PieChart,
  Pie,
  Cell,
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Legend,
} from 'recharts';

import { cn } from '@/lib/utils';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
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
  useDashboardSummary,
  useKPIs,
  useRevenueData,
  useSegmentData,
  useChurnData,
  useFunnelData,
} from '@/lib/api/hooks';
import type { KPIData, RevenueDataPoint, SegmentDataPoint, ChurnDataPoint, FunnelDataPoint, DashboardSummary } from '@/lib/api/types';
import { EmptyState } from '@/components/empty-state';
import { ErrorState } from '@/components/error-state';

export default function DashboardPage() {
  const { toast } = useToast();
  
  // Fetch dashboard data using React Query hooks
  const { data: summary, isLoading: summaryLoading, error: summaryError, refetch: refetchSummary } = useDashboardSummary();
  const { data: kpis = [], isLoading: kpisLoading, error: kpisError, refetch: refetchKPIs } = useKPIs();
  const { data: revenue = [], isLoading: revenueLoading, error: revenueError, refetch: refetchRevenue } = useRevenueData();
  const { data: segments = [], isLoading: segmentsLoading, error: segmentsError, refetch: refetchSegments } = useSegmentData();
  const { data: churn = [], isLoading: churnLoading, error: churnError, refetch: refetchChurn } = useChurnData();
  const { data: funnel = [], isLoading: funnelLoading, error: funnelError, refetch: refetchFunnel } = useFunnelData();
  
  const isLoading = summaryLoading || kpisLoading || revenueLoading || segmentsLoading || churnLoading || funnelLoading;
  const hasError = summaryError || kpisError || revenueError || segmentsError || churnError || funnelError;
  
  // Filter state
  const [dateRange, setDateRange] = React.useState('30d');
  const [department, setDepartment] = React.useState('all');
  const [region, setRegion] = React.useState('all');
  
  // Helper to refetch all data
  const refetchAll = () => {
    refetchSummary();
    refetchKPIs();
    refetchRevenue();
    refetchSegments();
    refetchChurn();
    refetchFunnel();
  };
  
  // Handle errors
  React.useEffect(() => {
    if (hasError) {
      const error = summaryError || kpisError || revenueError || segmentsError || churnError || funnelError;
      toast({
        title: 'Failed to load dashboard',
        description: error instanceof Error ? error.message : 'An error occurred',
        variant: 'destructive',
      });
    }
  }, [hasError, toast]);
  
  // Fallback mock data for when backend isn't ready
  const fallbackKPIs: KPIData[] = [
    { name: 'Total Revenue', value: '$2.4M', change: '+12.5%', trend: 'up', sparkline: [1.2, 1.3, 1.5, 1.4, 1.6, 1.8, 2.1, 2.0, 2.2, 2.4] },
    { name: 'Active Users', value: '12,345', change: '+8.2%', trend: 'up', sparkline: [8, 8.5, 9, 9.2, 9.8, 10.5, 11, 11.2, 11.8, 12.3] },
    { name: 'Avg. Order Value', value: '$187', change: '-2.1%', trend: 'down', sparkline: [195, 192, 189, 191, 188, 186, 187, 185, 187, 187] },
    { name: 'Conversion Rate', value: '3.2%', change: '+0.4%', trend: 'up', sparkline: [2.5, 2.6, 2.7, 2.8, 2.9, 3.0, 3.1, 3.1, 3.2, 3.2] },
    { name: 'Churn Rate', value: '2.1%', change: '-0.3%', trend: 'up', sparkline: [2.8, 2.6, 2.5, 2.4, 2.3, 2.2, 2.2, 2.1, 2.1, 2.1] },
    { name: 'Net Promoter Score', value: '67', change: '+3', trend: 'up', sparkline: [58, 60, 62, 61, 63, 64, 65, 66, 66, 67] },
  ];
  
  const fallbackRevenue: RevenueDataPoint[] = [
    { date: 'Jan', actual: 180, forecast: undefined, lower_bound: undefined, upper_bound: undefined },
    { date: 'Feb', actual: 210, forecast: undefined, lower_bound: undefined, upper_bound: undefined },
    { date: 'Mar', actual: 195, forecast: undefined, lower_bound: undefined, upper_bound: undefined },
    { date: 'Apr', actual: 240, forecast: undefined, lower_bound: undefined, upper_bound: undefined },
    { date: 'May', actual: 280, forecast: undefined, lower_bound: undefined, upper_bound: undefined },
    { date: 'Jun', actual: 320, forecast: undefined, lower_bound: undefined, upper_bound: undefined },
    { date: 'Jul', actual: 380, forecast: undefined, lower_bound: undefined, upper_bound: undefined },
    { date: 'Aug', actual: 360, forecast: 420, lower_bound: 390, upper_bound: 450 },
    { date: 'Sep', actual: undefined, forecast: 460, lower_bound: 420, upper_bound: 500 },
    { date: 'Oct', actual: undefined, forecast: 510, lower_bound: 460, upper_bound: 560 },
  ];
  
  const fallbackSegments: SegmentDataPoint[] = [
    { name: 'Enterprise', value: 45, percentage: 45, color: 'hsl(243, 75%, 59%)' },
    { name: 'Mid-Market', value: 30, percentage: 30, color: 'hsl(152, 76%, 40%)' },
    { name: 'SMB', value: 25, percentage: 25, color: 'hsl(197, 37%, 50%)' },
  ];
  
  const fallbackChurn: ChurnDataPoint[] = [
    { period: 'Jan', tier: 'Enterprise', churn_rate: 1.2, churned_count: 3, total_count: 250 },
    { period: 'Jan', tier: 'Mid-Market', churn_rate: 2.1, churned_count: 12, total_count: 570 },
    { period: 'Jan', tier: 'SMB', churn_rate: 3.5, churned_count: 42, total_count: 1200 },
    { period: 'Feb', tier: 'Enterprise', churn_rate: 1.0, churned_count: 2, total_count: 200 },
    { period: 'Feb', tier: 'Mid-Market', churn_rate: 2.3, churned_count: 14, total_count: 610 },
    { period: 'Feb', tier: 'SMB', churn_rate: 3.2, churned_count: 38, total_count: 1180 },
    { period: 'Mar', tier: 'Enterprise', churn_rate: 1.5, churned_count: 4, total_count: 265 },
    { period: 'Mar', tier: 'Mid-Market', churn_rate: 1.8, churned_count: 11, total_count: 610 },
    { period: 'Mar', tier: 'SMB', churn_rate: 2.9, churned_count: 34, total_count: 1170 },
    { period: 'Apr', tier: 'Enterprise', churn_rate: 0.8, churned_count: 2, total_count: 250 },
    { period: 'Apr', tier: 'Mid-Market', churn_rate: 2.0, churned_count: 12, total_count: 600 },
    { period: 'Apr', tier: 'SMB', churn_rate: 2.5, churned_count: 30, total_count: 1200 },
    { period: 'May', tier: 'Enterprise', churn_rate: 1.1, churned_count: 3, total_count: 270 },
    { period: 'May', tier: 'Mid-Market', churn_rate: 1.9, churned_count: 11, total_count: 580 },
    { period: 'May', tier: 'SMB', churn_rate: 2.2, churned_count: 26, total_count: 1180 },
  ];
  
  const fallbackFunnel: FunnelDataPoint[] = [
    { stage: 'Visitors', count: 100000, percentage: 100, conversion_rate: 100, dropoff_rate: 0 },
    { stage: 'Signups', count: 12000, percentage: 12, conversion_rate: 12, dropoff_rate: 88 },
    { stage: 'Activated', count: 8400, percentage: 8.4, conversion_rate: 70, dropoff_rate: 30 },
    { stage: 'Trial', count: 4200, percentage: 4.2, conversion_rate: 50, dropoff_rate: 50 },
    { stage: 'Paid', count: 2520, percentage: 2.52, conversion_rate: 60, dropoff_rate: 40 },
  ];

  const displayKPIs = kpis.length > 0 ? kpis : fallbackKPIs;
  const displayRevenue = revenue.length > 0 ? revenue : fallbackRevenue;
  const displaySegments = segments.length > 0 ? segments : fallbackSegments;
  const displayChurn = churn.length > 0 ? churn : fallbackChurn;
  const displayFunnel = funnel.length > 0 ? funnel : fallbackFunnel;

  if (isLoading && kpis.length === 0) {
    return (
      <div className="p-4 md:p-6 space-y-6">
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6">
          {Array.from({ length: 6 }).map((_, i) => (
            <Card key={i} className="border bg-card animate-pulse">
              <CardContent className="p-4">
                <div className="h-3 w-3/4 bg-muted rounded" />
                <div className="mt-2 h-8 w-1/2 bg-muted rounded" />
                <div className="mt-3 h-8 w-full bg-muted rounded" />
              </CardContent>
            </Card>
          ))}
        </div>
        <div className="grid gap-4 lg:grid-cols-3">
          <Card className="lg:col-span-2 border bg-card animate-pulse">
            <CardContent className="h-[280px]" />
          </Card>
          <Card className="border bg-card animate-pulse">
            <CardContent className="h-[200px]" />
          </Card>
        </div>
        <div className="grid gap-4 lg:grid-cols-2">
          <Card className="border bg-card animate-pulse">
            <CardContent className="h-[260px]" />
          </Card>
          <Card className="border bg-card animate-pulse">
            <CardContent className="h-[260px]" />
          </Card>
        </div>
      </div>
    );
  }

  if (hasError && kpis.length === 0) {
    return (
      <ErrorState
        title="Failed to load dashboard"
        message="Unable to fetch dashboard data from the server."
        onRetry={refetchAll}
      />
    );
  }

  return (
    <div className="p-4 md:p-6 space-y-6">
      {/* Filters bar */}
      <div className="flex flex-wrap items-center gap-3">
        <div className="flex items-center gap-2">
          <div className="flex items-center gap-2">
            <Button
              variant="outline"
              size="sm"
              className="h-9 gap-2"
              onClick={() => setDateRange('7d')}
            >
              <Calendar className="h-3.5 w-3.5" />
              7 days
            </Button>
            <Button
              variant={dateRange === '30d' ? 'default' : 'outline'}
              size="sm"
              className="h-9 gap-2"
              onClick={() => setDateRange('30d')}
            >
              <Calendar className="h-3.5 w-3.5" />
              30 days
            </Button>
            <Button
              variant={dateRange === '90d' ? 'default' : 'outline'}
              size="sm"
              className="h-9 gap-2"
              onClick={() => setDateRange('90d')}
            >
              <Calendar className="h-3.5 w-3.5" />
              90 days
            </Button>
            <Button
              variant={dateRange === '1y' ? 'default' : 'outline'}
              size="sm"
              className="h-9 gap-2"
              onClick={() => setDateRange('1y')}
            >
              <Calendar className="h-3.5 w-3.5" />
              1 year
            </Button>
          </div>
          <Select value={department} onValueChange={setDepartment}>
            <SelectTrigger className="h-9 w-[140px]">
              <Building2 className="mr-1.5 h-3.5 w-3.5 text-muted-foreground" />
              <SelectValue placeholder="All Departments" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All Departments</SelectItem>
              <SelectItem value="sales">Sales</SelectItem>
              <SelectItem value="marketing">Marketing</SelectItem>
              <SelectItem value="finance">Finance</SelectItem>
              <SelectItem value="ops">Operations</SelectItem>
            </SelectContent>
          </Select>
          <Select value={region} onValueChange={setRegion}>
            <SelectTrigger className="h-9 w-[140px]">
              <Globe className="mr-1.5 h-3.5 w-3.5 text-muted-foreground" />
              <SelectValue placeholder="All Regions" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All Regions</SelectItem>
              <SelectItem value="na">North America</SelectItem>
              <SelectItem value="emea">EMEA</SelectItem>
              <SelectItem value="apac">APAC</SelectItem>
              <SelectItem value="latam">LATAM</SelectItem>
            </SelectContent>
          </Select>
        </div>
        <div className="ml-auto flex items-center gap-2">
          <Button
            variant="outline"
            size="sm"
            className="h-9 gap-2"
            onClick={refetchAll}
            disabled={isLoading}
          >
            <RefreshCw className={cn('h-3.5 w-3.5', isLoading && 'animate-spin')} />
            Refresh
          </Button>
          <Button size="sm" className="h-9 gap-2">
            <Download className="h-3.5 w-3.5" />
            Export
          </Button>
        </div>
      </div>

      {/* KPI cards */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6">
        {displayKPIs.map((kpi) => (
          <Card key={kpi.name} className="border bg-card animate-fade-in-up">
            <CardContent className="p-4">
              <div className="flex items-center justify-between">
                <span className="text-xs font-medium text-muted-foreground">{kpi.name}</span>
                <Badge
                  variant="secondary"
                  className={cn(
                    'text-[10px] gap-0.5',
                    kpi.trend === 'up' ? 'text-emerald-600 bg-emerald-500/10' : 'text-red-600 bg-red-500/10'
                  )}
                >
                  {kpi.trend === 'up' ? (
                    <TrendingUp className="h-2.5 w-2.5" />
                  ) : (
                    <TrendingDown className="h-2.5 w-2.5" />
                  )}
                  {kpi.change}
                </Badge>
              </div>
              <div className="mt-2 text-2xl font-bold tracking-tight">{kpi.value}</div>
              <div className="mt-3 h-8">
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={kpi.sparkline.map((v, i) => ({ i, v }))}>
                    <defs>
                      <linearGradient id={`spark-${kpi.name}`} x1="0" y1="0" x2="0" y2="1">
                        <stop offset="0%" stopColor="hsl(var(--primary))" stopOpacity={0.3} />
                        <stop offset="100%" stopColor="hsl(var(--primary))" stopOpacity={0} />
                      </linearGradient>
                    </defs>
                    <Area
                      type="monotone"
                      dataKey="v"
                      stroke="hsl(var(--primary))"
                      strokeWidth={1.5}
                      fill={`url(#spark-${kpi.name})`}
                    />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            </CardContent>
          </Card>
        ))}
      </div>

      {/* Charts row 1 */}
      <div className="grid gap-4 lg:grid-cols-3">
        {/* Revenue chart */}
        <Card className="lg:col-span-2 border bg-card">
          <CardHeader>
            <div className="flex items-center justify-between">
              <div>
                <CardTitle className="text-base">Revenue & Forecast</CardTitle>
                <CardDescription className="text-xs">Monthly revenue with 3-month forecast</CardDescription>
              </div>
              <Badge variant="secondary" className="text-xs">
                {displayRevenue.filter(d => d.actual !== undefined).length} months + {displayRevenue.filter(d => d.forecast !== undefined).length} forecast
              </Badge>
            </div>
          </CardHeader>
          <CardContent>
            <div className="h-[280px]">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={displayRevenue}>
                  <defs>
                    <linearGradient id="actualGrad" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="0%" stopColor="hsl(243, 75%, 59%)" stopOpacity={0.3} />
                      <stop offset="100%" stopColor="hsl(243, 75%, 59%)" stopOpacity={0} />
                    </linearGradient>
                    <linearGradient id="forecastGrad" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="0%" stopColor="hsl(152, 76%, 40%)" stopOpacity={0.2} />
                      <stop offset="100%" stopColor="hsl(152, 76%, 40%)" stopOpacity={0} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" vertical={false} />
                  <XAxis dataKey="date" tick={{ fontSize: 11 }} stroke="hsl(var(--muted-foreground))" axisLine={false} tickLine={false} />
                  <YAxis tick={{ fontSize: 11 }} stroke="hsl(var(--muted-foreground))" axisLine={false} tickLine={false} tickFormatter={(v) => `$${v}K`} />
                  <Tooltip
                    contentStyle={{
                      borderRadius: '12px',
                      border: '1px solid hsl(var(--border))',
                      background: 'hsl(var(--popover))',
                      fontSize: '12px',
                    }}
                  />
                  <Area type="monotone" dataKey="actual" stroke="hsl(243, 75%, 59%)" strokeWidth={2} fill="url(#actualGrad)" name="Actual" />
                  {displayRevenue.some(d => d.forecast !== undefined) && (
                    <>
                      <Area type="monotone" dataKey="forecast" stroke="hsl(152, 76%, 40%)" strokeWidth={2} strokeDasharray="5 5" fill="url(#forecastGrad)" name="Forecast" />
                      <Area type="monotone" dataKey="lower_bound" stroke="none" fill="none" name="Lower" />
                      <Area type="monotone" dataKey="upper_bound" stroke="none" fill="hsl(152, 76%, 40%, 0.1)" name="Upper" />
                    </>
                  )}
                </AreaChart>
              </ResponsiveContainer>
            </div>
          </CardContent>
        </Card>

        {/* Segment pie */}
        <Card className="border bg-card">
          <CardHeader>
            <CardTitle className="text-base">Revenue by Segment</CardTitle>
            <CardDescription className="text-xs">Distribution across customer tiers</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="h-[200px]">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={displaySegments}
                    dataKey="value"
                    nameKey="name"
                    cx="50%"
                    cy="50%"
                    innerRadius={50}
                    outerRadius={80}
                    paddingAngle={2}
                  >
                    {displaySegments.map((entry, i) => (
                      <Cell key={i} fill={entry.color} />
                    ))}
                  </Pie>
                  <Tooltip
                    contentStyle={{
                      borderRadius: '12px',
                      border: '1px solid hsl(var(--border))',
                      background: 'hsl(var(--popover))',
                      fontSize: '12px',
                    }}
                  />
                </PieChart>
              </ResponsiveContainer>
            </div>
            <div className="mt-3 space-y-2">
              {displaySegments.map((seg) => (
                <div key={seg.name} className="flex items-center justify-between text-xs">
                  <div className="flex items-center gap-2">
                    <span className="h-2.5 w-2.5 rounded-full" style={{ background: seg.color }} />
                    <span className="text-muted-foreground">{seg.name}</span>
                  </div>
                  <span className="font-medium">{seg.value}%</span>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Charts row 2 */}
      <div className="grid gap-4 lg:grid-cols-2">
        {/* Churn by tier */}
        <Card className="border bg-card">
          <CardHeader>
            <CardTitle className="text-base">Churn by Tier</CardTitle>
            <CardDescription className="text-xs">Monthly churn events by customer segment</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="h-[260px]">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={displayChurn}>
                  <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" vertical={false} />
                  <XAxis dataKey="period" tick={{ fontSize: 11 }} stroke="hsl(var(--muted-foreground))" axisLine={false} tickLine={false} />
                  <YAxis tick={{ fontSize: 11 }} stroke="hsl(var(--muted-foreground))" axisLine={false} tickLine={false} />
                  <Tooltip
                    contentStyle={{
                      borderRadius: '12px',
                      border: '1px solid hsl(var(--border))',
                      background: 'hsl(var(--popover))',
                      fontSize: '12px',
                    }}
                  />
                  <Legend wrapperStyle={{ fontSize: '11px' }} />
                  <Bar dataKey="enterprise" stackId="a" fill="hsl(243, 75%, 59%)" name="Enterprise" radius={[0, 0, 0, 0]} />
                  <Bar dataKey="midMarket" stackId="a" fill="hsl(152, 76%, 40%)" name="Mid-Market" />
                  <Bar dataKey="smb" stackId="a" fill="hsl(197, 37%, 50%)" name="SMB" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </CardContent>
        </Card>

        {/* Conversion funnel */}
        <Card className="border bg-card">
          <CardHeader>
            <CardTitle className="text-base">Conversion Funnel</CardTitle>
            <CardDescription className="text-xs">From visitors to paid customers</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="space-y-3">
              {displayFunnel.map((stage, i) => (
                <div key={stage.stage}>
                  <div className="flex items-center justify-between text-xs mb-1">
                    <span className="font-medium">{stage.stage}</span>
                    <span className="text-muted-foreground">
                      {stage.count.toLocaleString()} ({stage.percentage}%)
                    </span>
                  </div>
                  <div className="h-8 rounded-lg bg-muted overflow-hidden">
                    <div
                      className="h-full rounded-lg transition-all duration-500"
                      style={{
                        width: `${stage.percentage}%`,
                        background: `linear-gradient(90deg, hsl(243, 75%, 59%), hsl(243, 75%, 49%))`,
                        animationDelay: `${i * 100}ms`,
                      }}
                    />
                  </div>
                </div>
              ))}
            </div>
            <div className="mt-4 rounded-lg bg-muted/50 p-3 text-xs text-muted-foreground">
              <span className="font-medium text-foreground">{displayFunnel[4]?.percentage || '2.6%'}%</span> overall conversion rate{' '}
              <span className="text-red-500">down 1.1%</span> from last month
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}