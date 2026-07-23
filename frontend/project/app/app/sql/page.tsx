'use client';

import * as React from 'react';
import {
  Play,
  Save,
  History,
  Plus,
  ChevronRight,
  ChevronDown,
  Table2,
  Database,
  Search,
  Clock,
  Copy,
  Download,
  RotateCcw,
  X,
} from 'lucide-react';

import { cn } from '@/lib/utils';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Input } from '@/components/ui/input';
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table';
import { ScrollArea } from '@/components/ui/scroll-area';
import { useToast } from '@/hooks/use-toast';
import {
  useSQLSchema,
  useSQLHistory,
  useExecuteSQL,
  useExplainSQL,
} from '@/lib/api/hooks';
import type { SQLSchema, SQLResult, SQLQueryHistory, SQLExecuteRequest, SQLExplainRequest } from '@/lib/api/types';
import { EmptyState } from '@/components/empty-state';
import { ErrorState } from '@/components/error-state';

export default function SQLWorkspacePage() {
  const { toast } = useToast();
  
  const { data: schema, isLoading: schemaLoading, error: schemaError, refetch: refetchSchema } = useSQLSchema();
  const { data: history = [], isLoading: historyLoading } = useSQLHistory();
  const executeMutation = useExecuteSQL();
  const explainMutation = useExplainSQL();
  
  const [expandedSchemas, setExpandedSchemas] = React.useState<string[]>(['public']);
  const [expandedTables, setExpandedTables] = React.useState<string[]>([]);
  const [query, setQuery] = React.useState(
    "SELECT date_trunc('month', date) as month,\n  SUM(amount) as revenue,\n  COUNT(DISTINCT customer_id) as customers,\n  SUM(amount) / COUNT(DISTINCT customer_id) as arpu\nFROM revenue\nWHERE date >= '2024-01-01'\nGROUP BY month\nORDER BY month DESC;"
  );
  const [activeTab, setActiveTab] = React.useState<'results' | 'history'>('results');
  const [results, setResults] = React.useState<SQLResult | null>(null);
  const [executing, setExecuting] = React.useState(false);
  const [explaining, setExplaining] = React.useState(false);
  const [executionTime, setExecutionTime] = React.useState<number | null>(null);

  const toggleSchema = (name: string) => {
    setExpandedSchemas((prev) =>
      prev.includes(name) ? prev.filter((s) => s !== name) : [...prev, name]
    );
  };

  const toggleTable = (name: string) => {
    setExpandedTables((prev) =>
      prev.includes(name) ? prev.filter((t) => t !== name) : [...prev, name]
    );
  };

  const insertTableName = (name: string) => {
    setQuery((prev) => prev + name);
  };

  const insertColumnName = (name: string) => {
    setQuery((prev) => prev + name);
  };

  const handleExecute = async () => {
    if (!query.trim() || executing) return;
    
    setExecuting(true);
    const startTime = Date.now();
    
    try {
      const response = await executeMutation.mutateAsync({ query, limit: 1000 });
      const elapsed = Date.now() - startTime;
      setExecutionTime(elapsed);
      setResults(response);
      setActiveTab('results');
      toast({ title: 'Query executed', description: `Completed in ${elapsed}ms (${response.row_count} rows)` });
    } catch (error: any) {
      toast({ title: 'Query failed', description: error.message, variant: 'destructive' });
    } finally {
      setExecuting(false);
    }
  };

  const handleExplain = async () => {
    if (!query.trim() || explaining) return;
    
    setExplaining(true);
    try {
      const response = await explainMutation.mutateAsync({ query });
      toast({ title: 'Query plan', description: 'Explanation generated' });
      // In a real app, show the plan in a modal or side panel
      console.log('Query plan:', response);
    } catch (error: any) {
      toast({ title: 'Explain failed', description: error.message, variant: 'destructive' });
    } finally {
      setExplaining(false);
    }
  };

  const handleSaveQuery = () => {
    // In a real app, this would save to the backend
    toast({ title: 'Query saved', description: 'Added to your saved queries' });
  };

  const clearResults = () => {
    setResults(null);
    setExecutionTime(null);
    setActiveTab('results');
  };

  if (schemaLoading && !schema) {
    return (
      <div className="flex h-full flex-col">
        <div className="animate-pulse space-y-2 border-b px-4 py-2.5">
          <div className="h-8 w-48 bg-muted rounded" />
        </div>
        <div className="flex flex-1 overflow-hidden">
          <aside className="hidden w-64 shrink-0 border-r md:block">
            <div className="h-[calc(100%-57px)] bg-muted" />
          </aside>
          <div className="flex flex-1 flex-col overflow-hidden">
            <div className="border-b bg-muted h-40" />
            <div className="flex-1 bg-muted" />
          </div>
        </div>
      </div>
    );
  }

  if (schemaError && !schema) {
    return (
      <ErrorState
        title="Failed to load schema"
        message="Unable to fetch database schema from the server."
        onRetry={refetchSchema}
      />
    );
  }

  return (
    <div className="flex h-full flex-col">
      {/* Toolbar */}
      <div className="flex items-center gap-2 border-b px-4 py-2.5">
        <Button size="sm" className="h-8 gap-1.5 text-xs" onClick={handleExecute} disabled={executing || !query.trim()}>
          <Play className="h-3.5 w-3.5" />
          {executing ? 'Running...' : 'Run'}
          <kbd className="ml-1 rounded bg-primary-foreground/20 px-1 text-[10px]">⌘↵</kbd>
        </Button>
        <Button variant="outline" size="sm" className="h-8 gap-1.5 text-xs" onClick={handleSaveQuery}>
          <Save className="h-3.5 w-3.5" />
          Save Query
        </Button>
        <Button variant="outline" size="sm" className="h-8 gap-1.5 text-xs" onClick={handleExplain} disabled={explaining || !query.trim()}>
          <RotateCcw className="h-3.5 w-3.5" />
          Explain
        </Button>
        <Button variant="outline" size="sm" className="h-8 gap-1.5 text-xs" onClick={clearResults} disabled={!results}>
          <X className="h-3.5 w-3.5" />
          Clear
        </Button>
        <div className="ml-auto flex items-center gap-2">
          <Badge variant="secondary" className="text-[10px] gap-1">
            <Database className="h-2.5 w-2.5" />
            PostgreSQL — Production
          </Badge>
        </div>
      </div>

      <div className="flex flex-1 overflow-hidden">
        {/* Schema browser */}
        <aside className="hidden w-64 shrink-0 border-r md:block">
          <div className="border-b p-3">
            <div className="relative">
              <Search className="pointer-events-none absolute left-2.5 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-muted-foreground" />
              <Input placeholder="Search schema..." className="h-8 pl-8 text-xs" />
            </div>
          </div>
          <ScrollArea className="h-[calc(100%-57px)]">
            <div className="p-2">
              {schema?.schemas?.map((schema: any) => (
                <div key={schema.name}>
                  <button
                    onClick={() => toggleSchema(schema.name)}
                    className="flex w-full items-center gap-1.5 rounded-lg px-2 py-1.5 text-xs font-medium hover:bg-muted"
                  >
                    {expandedSchemas.includes(schema.name) ? (
                      <ChevronDown className="h-3.5 w-3.5 text-muted-foreground" />
                    ) : (
                      <ChevronRight className="h-3.5 w-3.5 text-muted-foreground" />
                    )}
                    <Database className="h-3.5 w-3.5 text-indigo-500" />
                    {schema.name}
                  </button>
                  {expandedSchemas.includes(schema.name) && (
                    <div className="ml-3 border-l pl-2">
                      {schema.tables?.map((table: any) => (
                        <div key={table.name}>
                          <button
                            onClick={() => toggleTable(table.name)}
                            className="flex w-full items-center gap-1.5 rounded-lg px-2 py-1.5 text-xs hover:bg-muted"
                          >
                            {expandedTables.includes(table.name) ? (
                              <ChevronDown className="h-3 w-3 text-muted-foreground" />
                            ) : (
                              <ChevronRight className="h-3 w-3 text-muted-foreground" />
                            )}
                            <Table2 className="h-3.5 w-3.5 text-emerald-500" />
                            {table.name}
                          </button>
                          {expandedTables.includes(table.name) && (
                            <div className="ml-5 border-l pl-2">
                              {table.columns?.map((col: any) => (
                                <button
                                  key={col.name}
                                  onClick={() => insertColumnName(col.name)}
                                  className="flex items-center gap-1.5 rounded px-2 py-1 text-[11px] text-muted-foreground hover:bg-muted"
                                >
                                  <span className="h-1 w-1 rounded-full bg-muted-foreground/40" />
                                  {col.name} <span className="text-[10px] text-muted-foreground/60">({col.type})</span>
                                </button>
                              ))}
                            </div>
                          )}
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              ))}
            </div>
          </ScrollArea>
        </aside>

        {/* Editor + Results */}
        <div className="flex flex-1 flex-col overflow-hidden">
          {/* Editor */}
          <div className="border-b">
            <div className="flex items-center gap-2 border-b bg-muted/30 px-3 py-1.5">
              <span className="text-xs font-medium">Query 1</span>
              <span className="text-[10px] text-muted-foreground">Untitled</span>
              <span className="ml-auto text-[10px] text-muted-foreground">SQL</span>
            </div>
            <textarea
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === 'Enter' && (e.metaKey || e.ctrlKey)) {
                  e.preventDefault();
                  handleExecute();
                }
              }}
              className="h-40 w-full resize-none bg-background p-4 font-mono text-sm leading-relaxed outline-none"
              spellCheck={false}
              placeholder="Write your SQL query here..."
            />
          </div>

          {/* Results / History tabs */}
          <div className="flex items-center gap-1 border-b px-3 py-1.5">
            <button
              onClick={() => setActiveTab('results')}
              className={cn(
                'rounded-md px-3 py-1 text-xs font-medium transition-colors',
                activeTab === 'results'
                  ? 'bg-primary/10 text-primary'
                  : 'text-muted-foreground hover:text-foreground'
              )}
            >
              Results
            </button>
            <button
              onClick={() => setActiveTab('history')}
              className={cn(
                'rounded-md px-3 py-1 text-xs font-medium transition-colors',
                activeTab === 'history'
                  ? 'bg-primary/10 text-primary'
                  : 'text-muted-foreground hover:text-foreground'
              )}
            >
              History
            </button>
            <div className="ml-auto flex items-center gap-2 text-[10px] text-muted-foreground">
              {activeTab === 'results' ? (
                <>
                  <Badge variant="secondary" className="text-[10px] gap-1">
                    <Clock className="h-2.5 w-2.5" />
                    {executionTime ? `${executionTime}ms` : '—'}
                  </Badge>
                  {results && <span>{results.row_count} rows</span>}
                  <Button variant="ghost" size="icon" className="h-7 w-7" disabled={!results}>
                    <Download className="h-3.5 w-3.5" />
                  </Button>
                </>
              ) : (
                <span>{history.length} queries</span>
              )}
            </div>
          </div>

          {/* Results table / History */}
          <ScrollArea className="flex-1">
            {activeTab === 'results' ? (
              results ? (
                <Table>
                  <TableHeader>
                    <TableRow>
                      {results.columns?.map((col: string) => (
                        <TableHead key={col} className="text-xs">{col}</TableHead>
                      ))}
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {results.rows?.map((row: any[], i: number) => (
                      <TableRow key={i}>
                        {row.map((cell: any, j: number) => (
                          <TableCell key={j} className="font-mono text-xs">{String(cell)}</TableCell>
                        ))}
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              ) : (
                <div className="flex flex-col items-center justify-center h-64 text-center text-muted-foreground">
                  <Database className="h-12 w-12 text-muted-foreground/30" />
                  <p className="mt-4 text-sm">No results yet. Run a query to see data.</p>
                </div>
              )
            ) : (
              <div className="p-3 space-y-2">
                {history.length === 0 ? (
                  <div className="text-center py-8 text-muted-foreground">
                    <History className="h-12 w-12 mx-auto text-muted-foreground/30" />
                    <p className="mt-2 text-sm">No query history yet</p>
                  </div>
                ) : (
                  history.map((h) => (
                    <div
                      key={h.id}
                      className="group rounded-lg border p-3 hover:bg-muted/50 transition-colors cursor-pointer"
                      onClick={() => {
                        setQuery(h.query);
                        setActiveTab('results');
                      }}
                    >
                      <div className="flex items-center justify-between text-xs text-muted-foreground">
                        <span className="flex items-center gap-1.5">
                          <Clock className="h-3 w-3" />
                          {h.executed_at ? new Date(h.executed_at).toLocaleTimeString() : h.time}
                        </span>
                        <div className="flex items-center gap-2">
                          <Badge variant="secondary" className="text-[10px]">
                            {h.execution_time_ms ? `${h.execution_time_ms}ms` : h.duration}
                          </Badge>
                          <Button variant="ghost" size="icon" className="h-6 w-6 opacity-0 group-hover:opacity-100" onClick={(e) => { e.stopPropagation(); navigator.clipboard.writeText(h.query); toast({ title: 'Copied' }); }}>
                            <Copy className="h-3 w-3" />
                          </Button>
                        </div>
                      </div>
                      <code className="mt-1.5 block truncate font-mono text-xs">{h.query}</code>
                    </div>
                  )))}
              </div>
            )}
          </ScrollArea>
        </div>
      </div>
    </div>
  );
}