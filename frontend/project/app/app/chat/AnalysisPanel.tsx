'use client';

import {
  Sparkles,
  Brain,
  ClipboardList,
  Database,
  BarChart3,
  LineChart,
  FileText,
  CheckCircle2,
} from 'lucide-react';
import { cn } from '@/lib/utils';
import { Badge } from '@/components/ui/badge';
import { ScrollArea } from '@/components/ui/scroll-area';
import { useChatTools } from '@/lib/api/hooks';

const stepIcons = [Brain, ClipboardList, Database, BarChart3, LineChart, FileText, CheckCircle2];

const analysisSteps = [
  { label: 'Thinking', description: 'Understanding your request' },
  { label: 'Planning', description: 'Creating execution plan' },
  { label: 'Running SQL', description: 'Querying data sources' },
  { label: 'Analyzing', description: 'Processing results' },
  { label: 'Generating Charts', description: 'Creating visualizations' },
  { label: 'Writing Report', description: 'Synthesizing insights' },
  { label: 'Completed', description: 'Analysis complete' },
];

interface AnalysisPanelProps {
  currentStep: number;
  isStreaming: boolean;
}

export function AnalysisPanel({ currentStep, isStreaming }: AnalysisPanelProps) {
  const { data: tools = [] } = useChatTools();

  return (
    <aside className="hidden w-80 shrink-0 border-l bg-background lg:block">
      <div className="flex h-full flex-col">
        <div className="border-b px-4 py-4">
          <div className="flex items-center gap-2">
            <Sparkles className="h-4 w-4 text-primary" />
            <h3 className="text-sm font-semibold">Analysis Status</h3>
          </div>
          <p className="mt-1 text-xs text-muted-foreground">
            {isStreaming ? 'Analyzing your request...' : 'Last analysis completed'}
          </p>
        </div>

        <ScrollArea className="flex-1">
          <div className="p-4 space-y-2">
            {analysisSteps.map((step, i) => {
              const Icon = stepIcons[i];
              const isComplete = i < currentStep;
              const isActive = i === currentStep && isStreaming;
              const isPending = i > currentStep;

              return (
                <div
                  key={step.label}
                  className={cn(
                    'rounded-xl border p-3 transition-all',
                    isActive && 'border-primary/30 bg-primary/5 shadow-soft',
                    isComplete && 'border-emerald-500/20 bg-emerald-500/5',
                    isPending && 'opacity-50'
                  )}
                >
                  <div className="flex items-center gap-3">
                    <div
                      className={cn(
                        'flex h-8 w-8 items-center justify-center rounded-lg transition-colors',
                        isComplete && 'bg-emerald-500 text-white',
                        isActive && 'bg-primary text-primary-foreground',
                        isPending && 'bg-muted text-muted-foreground'
                      )}
                    >
                      {isComplete ? (
                        <CheckCircle2 className="h-4 w-4" />
                      ) : isActive ? (
                        <Icon className="h-4 w-4 animate-pulse-soft" />
                      ) : (
                        <Icon className="h-4 w-4" />
                      )}
                    </div>
                    <div className="flex-1 min-w-0">
                      <div className="text-sm font-medium">{step.label}</div>
                      <div className="text-xs text-muted-foreground">{step.description}</div>
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        </ScrollArea>

        <div className="border-t p-4">
          <div className="rounded-xl bg-muted/50 p-3">
            <div className="flex items-center gap-2 text-xs font-medium text-muted-foreground">
              <Sparkles className="h-3.5 w-3.5" />
              Available Tools
            </div>
            <div className="mt-2 space-y-1.5">
              {tools.slice(0, 5).map((tool) => (
                <div key={tool.name} className="flex items-center justify-between text-xs">
                  <span className="text-muted-foreground">{tool.name}</span>
                  <Badge variant={tool.enabled ? 'default' : 'secondary'} className="text-[10px]">
                    {tool.enabled ? 'Ready' : 'Disabled'}
                  </Badge>
                </div>
              ))}
              {tools.length > 5 && (
                <div className="text-xs text-muted-foreground text-center">
                  +{tools.length - 5} more tools
                </div>
              )}
            </div>
          </div>
        </div>

        <div className="border-t p-4">
          <div className="rounded-xl bg-muted/50 p-3">
            <div className="flex items-center gap-2 text-xs font-medium text-muted-foreground">
              <Database className="h-3.5 w-3.5" />
              Data Sources Used
            </div>
            <div className="mt-2 space-y-1.5">
              <div className="flex items-center justify-between text-xs">
                <span>PostgreSQL — Production</span>
                <Badge variant="secondary" className="text-[10px]">2 queries</Badge>
              </div>
              <div className="flex items-center justify-between text-xs">
                <span>Snowflake — Analytics</span>
                <Badge variant="secondary" className="text-[10px]">1 query</Badge>
              </div>
            </div>
          </div>
        </div>
      </div>
    </aside>
  );
}
