# Lumina AI — Backend Architecture (LangGraph Core)

> Production-ready, multi-tenant AI Data Analyst SaaS
> Principal Architect Design Document
> LangGraph is the central AI orchestration engine. n8n is optional, for scheduled integrations only.

---

## Table of Contents

1. [High-Level Architecture Diagram](#1-high-level-architecture-diagram)
2. [Service Architecture](#2-service-architecture)
3. [LangGraph Supervisor Agent Architecture](#3-langgraph-supervisor-agent-architecture)
4. [Specialized AI Agents](#4-specialized-ai-agents)
5. [Tool Registry](#5-tool-registry)
6. [Folder Structure](#6-folder-structure)
7. [Database Schema](#7-database-schema)
8. [API Specification](#8-api-specification)
9. [Service Communication](#9-service-communication)
10. [Authentication Flow](#10-authentication-flow)
11. [Data Flow](#11-data-flow)
12. [Deployment Architecture](#12-deployment-architecture)
13. [Scalability Strategy](#13-scalability-strategy)

---

## 1. High-Level Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────────────┐
│                              CLIENT TIER                                  │
│                                                                          │
│   Next.js (Vercel)              Optional n8n           External Integrations│
│   ┌──────────────┐              ┌──────────┐           ┌──────────────┐   │
│   │  SSR / CSR   │              │ Scheduled│           │  Slack / Hub  │   │
│   │  App Router   │              │ Auto only│           │  Spot / Sheets │   │
│   └──────┬───────┘              └────┬─────┘           └──────────────┘   │
└──────────┼──────────────────────────┼─────────────────────────────────────┘
           │                          │
           ▼                          ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                            API GATEWAY                                   │
│                                                                          │
│   FastAPI (Railway)                                                      │
│   ┌──────────────────────────────────────────────────────────────────┐   │
│   │  Rate Limiting  →  JWT Auth  →  Tenant Resolution  →  Router     │   │
│   └──────────────────────────────────────────────────────────────────┘   │
└──────────┬───────────────────────────────────────────────────────────────┘
           │
           ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                    LANGGRAPH SUPERVISOR AGENT                             │
│                    (Core AI Orchestration)                                │
│                                                                          │
│   ┌──────────────────────────────────────────────────────────────────┐   │
│   │  Supervisor Agent                                                │   │
│   │  ├── Planner          ── decomposes user request into sub-tasks  │   │
│   │  ├── Reasoner         ── logical reasoning over results           │   │
│   │  ├── Memory Manager   ── short-term + long-term memory           │   │
│   │  ├── Reflection Node   ── self-evaluation + quality check        │   │
│   │  ├── Decision Engine  ── selects agent + tool per sub-task       │   │
│   │  ├── Tool Router       ── dispatches to registered tools          │   │
│   │  └── Error Recovery   ── retry, fallback, graceful degradation   │   │
│   └──────────────────────────────────────────────────────────────────┘   │
│                                                                          │
│   ┌────────┬────────┬────────┬────────┬────────┬────────┬────────┐       │
│   │  SQL   │ Analyst│ Python │ Visual │ Report │ Recom- │ Know-  │       │
│   │  Agent │  Agent │  Agent │  Agent │  Agent │  Agent │ ledge  │       │
│   │        │        │        │        │        │        │ Agent   │       │
│   └────────┴────────┴────────┴────────┴────────┴────────┴────────┘       │
│                                                                          │
│   ┌──────────────────────────────────────────────────────────────────┐   │
│   │                      TOOL REGISTRY                                │   │
│   │  SQL │ Python │ Charts │ CSV │ Excel │ PDF │ PPT │ Email │ REST │   │
│   │  Storage │ Search │ Forecast │ Anomaly │ Schema │ Knowledge │ ...│   │
│   └──────────────────────────────────────────────────────────────────┘   │
└──────────┬───────────────────────────────────────────────────────────────┘
           │
           ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                        DATA & INFRASTRUCTURE                             │
│                                                                          │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  │
│  │  Supabase     │  │  Supabase    │  │  Supabase    │  │  Vector      │  │
│  │  PostgreSQL   │  │  Auth        │  │  Storage     │  │  Store (pg)  │  │
│  │  + RLS        │  │              │  │              │  │              │  │
│  └──────────────┘  └──────────────┘  └──────────────┘  └──────────────┘  │
│                                                                          │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  │
│  │  Redis        │  │  n8n         │  │  LLM APIs     │  │  Monitoring  │  │
│  │  (Cache/Queue)│  │  (Optional)  │  │  (OpenAI etc) │  │  (Sentry/OG) │  │
│  └──────────────┘  └──────────────┘  └──────────────┘  └──────────────┘  │
└─────────────────────────────────────────────────────────────────────────┘
```

### Key Architectural Change

```
BEFORE:  FastAPI → Conversation Service → AI Orchestrator → n8n (workflow engine)
AFTER:   FastAPI → LangGraph Supervisor Agent → Specialized Agents → Tool Registry → Data Sources
                                                       │
                                                       └── n8n is OPTIONAL, only for
                                                           scheduled external automations
```

### Request Lifecycle (Happy Path)

```
User asks: "Why did revenue decrease this month and what should I do about it?"
    │
    ▼
Next.js → POST /chat/conversations/{id}/messages
    │
    ▼
FastAPI Gateway
    │  ├── Rate limit check (Redis)
    │  ├── JWT verification (Supabase Auth)
    │  └── Tenant resolution (org_id from JWT)
    │
    ▼
Conversation Service
    │  ├── Persist user message
    │  ├── Retrieve conversation memory
    │  └── Dispatch to LangGraph Supervisor Agent
    │
    ▼
LangGraph Supervisor Agent
    │
    ├── [Planner]          → Decompose: 1) Query revenue data 2) Analyze trend
    │                        3) Identify causes 4) Generate recommendations
    │
    ├── [Memory Manager]   → Load org memory, glossary, prior conversation context
    │
    ├── [Decision Engine]  → Route sub-tasks to specialized agents:
    │    ├── Sub-task 1 → SQL Agent        (tool: sql_writer + sql_executor)
    │    ├── Sub-task 2 → Analyst Agent     (tool: anomaly_detector)
    │    ├── Sub-task 3 → Reasoner          (cross-reference results)
    │    ├── Sub-task 4 → Visualizer Agent  (tool: chart_generator)
    │    └── Sub-task 5 → Recommendation Agent (tool: knowledge_search)
    │
    ├── [Tool Router]      → Dispatch each agent's tool calls to Tool Registry
    │
    ├── [Reflection Node]  → Evaluate: Are results complete? Accurate? Missing context?
    │    └── If insufficient → loop back to Planner with reflection feedback
    │
    ├── [Error Recovery]  → If any agent/tool fails → retry, fallback, or graceful degrade
    │
    └── [Memory Manager]   → Store summary in long-term memory + embeddings
    │
    ▼
Conversation Service
    │  ├── Persist assistant message
    │  ├── Stream via SSE (chunked response)
    │  └── Write audit log
    │
    ▼
Next.js ← SSE stream (progress + chunks + charts + recommendations)
```

---

## 2. Service Architecture

Each service is a self-contained module within the FastAPI application. They share the same process boundary but are organized for future extraction into independent microservices.

### 2.1 Service Catalog

| Service | Responsibility | Key Dependencies |
|---|---|---|
| **Auth Service** | Session validation, JWT refresh, org resolution, API key management | Supabase Auth, PostgreSQL |
| **Conversation Service** | CRUD for conversations/messages, streaming dispatch, context assembly | PostgreSQL, Redis, Supervisor Agent |
| **Supervisor Agent** | LangGraph state machine: plan → reason → delegate → reflect → recover → respond | LLM APIs, Specialized Agents, Tool Registry, Memory Service |
| **Memory Service** | Short-term (conversation) and long-term (org-level) memory, vector embeddings | PostgreSQL (pgvector), Redis |
| **Connector Manager** | Manage data source connections, schema discovery, metadata sync, health monitoring | PostgreSQL, Customer DBs |
| **Report Engine** | Generate PDF/Excel/PPT reports, schedule recurring reports | Supabase Storage, Tool Registry |
| **File Service** | Upload, parse, and store files (CSV, Excel, PDF, JSON, images) | Supabase Storage, PostgreSQL, File Processing Agent |
| **Audit Log Service** | Append-only audit trail for every state-changing action | PostgreSQL |
| **Notification Service** | In-app, email, Slack, webhook notifications | Supabase Realtime, Email provider |
| **Settings Service** | Org-level and user-level settings, feature flags | PostgreSQL, Redis |
| **Automation Service** | Optional n8n integration for scheduled external automations only | n8n API (optional), Redis |

### 2.2 n8n Role Change

```
BEFORE (n8n as primary workflow engine):
  - All AI workflows routed through n8n
  - n8n triggers report generation, anomaly scans, data syncs
  - n8n is a required dependency

AFTER (n8n as optional integration):
  - LangGraph handles ALL AI reasoning, planning, and execution
  - n8n is only used for:
    ├── Scheduled external webhooks (e.g., Monday 9am Slack report)
    ├── Third-party integrations (e.g., push to Google Sheets)
    └── External notification routing (e.g., email via SendGrid)
  - n8n is NOT required for:
    ├── AI reasoning or planning
    ├── Tool selection or execution
    ├── Memory management
    ├── Report generation
    ├── Anomaly detection
    └── Any core AI functionality
  - The system runs fully without n8n deployed
```

---

## 3. LangGraph Supervisor Agent Architecture

The Supervisor Agent is the central LangGraph state machine. It receives a user message, plans the approach, delegates sub-tasks to specialized agents, reflects on results, recovers from errors, and produces the final response.

### 3.1 Graph Topology

```
                    ┌──────────┐
                    │  START   │
                    └────┬─────┘
                         ▼
              ┌─────────────────────┐
              │   Memory Manager     │  Load org memory, conversation history,
              │   (Load Context)     │  glossary, schema metadata, knowledge
              └──────────┬──────────┘
                         ▼
              ┌─────────────────────┐
              │   Planner            │  Decompose user request into sub-tasks
              │                      │  Output: ordered list of PlanStep objects
              └──────────┬──────────┘
                         ▼
              ┌─────────────────────┐
              │   Decision Engine    │  For each sub-task, select the best
              │                      │  specialized agent + required tools
              └──────────┬──────────┘
                         ▼
                 ┌──────────────┐
                 │  Agent Loop  │──────────────────────────────┐
                 │  (dispatch)  │                              │
                 └──────┬───────┘                              │
                        │                                      │
           ┌────────────┼────────────┐                        │
           │            │            │                        │
           ▼            ▼            ▼                        │
     ┌──────────┐ ┌──────────┐ ┌──────────┐                   │
     │ SQL Agent│ │ Analyst  │ │ Visual   │  ... (any agent)  │
     │          │ │ Agent    │ │ Agent    │                   │
     └────┬─────┘ └────┬─────┘ └────┬─────┘                   │
          │            │            │                          │
          ▼            ▼            ▼                          │
     ┌──────────────────────────────────┐                     │
     │        Tool Router                 │                     │
     │  (dispatch to registered tools)    │                     │
     └──────────────┬───────────────────┘                     │
                    │                                          │
                    ▼                                          │
           ┌────────────────┐                                 │
           │  Reasoner       │  Combine + reason over all      │
           │                 │  agent outputs                  │
           └───────┬─────────┘                                 │
                   ▼                                           │
           ┌────────────────┐                                 │
           │  Reflection     │  Self-evaluate:                 │
           │  Node           │  - Is the answer complete?      │
           │                 │  - Are there gaps?               │
           │                 │  - Is the data trustworthy?      │
           └───────┬─────────┘                                 │
                   │                                          │
              ┌────┴────┐                                     │
              │         │                                     │
        PASS  ▼         ▼  NEEDS_MORE                         │
    ┌──────────────┐  ┌──────────────┐                         │
    │  Memory       │  │  Re-plan     │  Feed reflection       │
    │  Manager      │  │  (loop back  │  back to Planner,      │
    │  (Store)      │  │   to Planner)│  refine approach       │
    └──────┬───────┘  └──────────────┘                         │
           │                │                                 │
           │                └──────────────────────────────────┘
           ▼
    ┌────────────────┐
    │  Error Recovery │  (intercepts failures at any node)
    │  (checkpoint)   │  retry → fallback → graceful degrade
    └───────┬────────┘
            ▼
       ┌──────────┐
       │   END    │
       └──────────┘
```

### 3.2 Supervisor State Object

The Supervisor Agent maintains a shared state object passed through every node:

```
SupervisorState:
  # Identity & Context
  org_id: str
  conversation_id: str
  user_id: str
  user_message: str

  # Planning
  plan: list[PlanStep]           # Ordered sub-tasks
  current_step_index: int

  # Agent Dispatch
  agent_assignments: dict[int, str]   # step_index → agent_name
  agent_results: dict[int, AgentResult]

  # Tool Calls
  tool_calls: list[ToolCall]    # All tool invocations across agents

  # Reasoning
  reasoning_trace: list[str]    # Step-by-step reasoning log
  combined_analysis: Optional[Analysis]

  # Reflection
  reflection: Optional[ReflectionResult]
  reflection_count: int         # Max 3 re-planning loops
  is_complete: bool

  # Memory
  loaded_context: Context        # Memory + glossary + schema + knowledge
  memory_updates: list[MemoryUpdate]

  # Output
  response_text: str
  charts: list[ChartSpec]
  recommendations: list[Recommendation]
  report: Optional[Report]

  # Execution
  status: enum (thinking, planning, dispatching, reasoning,
                 reflecting, completed, error)
  error: Optional[str]
  total_tokens: int
  total_cost_usd: float
  latency_ms: int
```

### 3.3 Core Nodes

#### Planner Node

```
Input:  user_message + loaded_context
Output: plan (list[PlanStep])

Responsibilities:
  - Decompose the user's question into ordered sub-tasks
  - Each PlanStep has: description, required_capabilities, expected_output
  - Example: "Why did revenue decrease?" →
      Step 1: "Query monthly revenue for last 12 months" (needs: sql)
      Step 2: "Analyze month-over-month trend" (needs: analysis)
      Step 3: "Identify top 3 contributing factors" (needs: sql + analysis)
      Step 4: "Create trend visualization" (needs: chart)
      Step 5: "Generate actionable recommendations" (needs: knowledge + reasoning)
```

#### Reasoner Node

```
Input:  agent_results + tool_calls
Output: reasoning_trace + combined_analysis

Responsibilities:
  - Synthesize outputs from multiple specialized agents
  - Cross-reference data points for consistency
  - Identify causal relationships (e.g., "marketing spend decreased → revenue decreased")
  - Detect contradictions between agent outputs
  - Produce a coherent reasoning chain
```

#### Memory Manager Node

```
Input:  org_id + conversation_id + user_message
Output: loaded_context (for input) / memory_updates (for output)

Responsibilities:
  LOAD (before planning):
  - Retrieve conversation history (last N messages)
  - Retrieve conversation summary
  - Retrieve org-level long-term memory
  - Retrieve relevant business glossary terms
  - Retrieve relevant schema metadata (via vector search)
  - Retrieve relevant knowledge base entries (via vector search)

  STORE (after completion):
  - Generate conversation summary
  - Extract key facts → store in long-term memory
  - Generate embeddings for semantic recall
  - Update org memory state
```

#### Reflection Node

```
Input:  combined_analysis + plan + agent_results
Output: reflection (ReflectionResult)

Responsibilities:
  - Evaluate completeness: Did all plan steps produce results?
  - Evaluate accuracy: Do numbers cross-check?
  - Evaluate gaps: Is there missing context or data?
  - Evaluate quality: Is the narrative clear and actionable?
  - Decision: PASS → proceed to output, or NEEDS_MORE → re-plan

ReflectionResult:
  verdict: enum (pass, needs_more)
  feedback: str          # Specific feedback for re-planning
  gaps: list[str]        # Identified gaps
  confidence: float      # 0.0–1.0
```

#### Decision Engine Node

```
Input:  plan + loaded_context
Output: agent_assignments (step_index → agent_name)

Responsibilities:
  - For each PlanStep, determine which specialized agent(s) can fulfill it
  - Match step.required_capabilities against agent.capabilities
  - Select the best agent (or multiple agents for complex steps)
  - Resolve tool dependencies for each agent

Routing Logic:
  "query data"           → SQL Agent
  "analyze trend"        → Business Analyst Agent
  "run statistical model"→ Python Analysis Agent
  "create chart"         → Visualization Agent
  "generate report"      → Reporting Agent
  "recommend actions"    → Recommendation Agent
  "search knowledge"     → Knowledge Agent
  "process file"         → File Processing Agent
  "combine + reason"     → Reasoner (internal)
```

#### Tool Router Node

```
Input:  agent tool requests
Output: tool_call results

Responsibilities:
  - Receive tool invocation requests from specialized agents
  - Look up tool in Tool Registry
  - Validate input against tool schema
  - Execute tool (sync or async)
  - Return structured result
  - Log every call to tool_calls table
  - On failure → trigger Error Recovery
```

#### Error Recovery Node

```
Input:  error from any node
Output: recovery action (retry / fallback / degrade)

Responsibilities:
  - Intercept failures at any graph node
  - Strategy selection:
    ├── LLM timeout → retry with smaller context (max 3 retries)
    ├── SQL error → retry with simplified query, or ask user for clarification
    ├── Tool unavailable → fallback to alternative tool
    ├── Agent failure → retry with different agent, or skip step
    └── Unrecoverable → graceful degradation with partial results
  - Log error to agent_steps table
  - Update SupervisorState.status and error fields
  - LangGraph checkpoint: resume from last successful node on retry
```

---

## 4. Specialized AI Agents

Each specialized agent is a sub-graph within the LangGraph supervisor. The supervisor delegates sub-tasks to agents, and each agent executes its own internal reasoning loop using its registered tools.

### 4.1 Agent Registry

| Agent | Purpose | Registered Tools | When Invoked |
|---|---|---|---|
| **SQL Agent** | Generate + execute SQL against customer data sources | `sql_writer`, `sql_executor`, `schema_discoverer`, `sql_validator` | Any data retrieval, filtering, aggregation |
| **Business Analyst Agent** | Statistical analysis, trend detection, anomaly identification | `anomaly_detector`, `trend_analyzer`, `statistical_summary`, `correlation_analyzer` | "Analyze", "find anomalies", "what changed" |
| **Python Analysis Agent** | Run Python code for advanced modeling, forecasting, custom analysis | `python_executor`, `forecast_model`, `regression_analysis` | "Forecast", "predict", "run model", "correlation" |
| **Visualization Agent** | Generate chart specs and dashboard layouts | `chart_generator`, `dashboard_builder`, `chart_recommender` | "Visualize", "chart", "dashboard", "plot" |
| **Reporting Agent** | Compose narrative reports, export to PDF/Excel/PPT | `report_writer`, `pdf_exporter`, `excel_exporter`, `ppt_exporter` | "Generate report", "board report", "export" |
| **Recommendation Agent** | Generate actionable business recommendations | `knowledge_search`, `best_practices_lookup`, `benchmark_comparator` | "What should I do", "recommend", "suggest actions" |
| **Knowledge Agent** | Search org knowledge base, glossary, and external sources | `knowledge_search`, `glossary_lookup`, `web_search`, `semantic_search` | Domain-specific questions, term definitions |
| **File Processing Agent** | Parse uploaded files, extract data, generate summaries | `csv_parser`, `excel_parser`, `pdf_parser`, `json_parser`, `image_ocr` | "Analyze this file", file uploads |

### 4.2 Agent Internal Architecture

Each specialized agent follows the same internal pattern:

```
┌─────────────────────────────────────────────┐
│              Specialized Agent               │
│                                              │
│  ┌──────────┐    ┌──────────┐    ┌────────┐ │
│  │  Receive  │───▶│  Agent   │───▶│ Output │ │
│  │  Sub-task │    │  Reason  │    │ Result │ │
│  └──────────┘    └────┬─────┘    └────────┘ │
│                        │                      │
│                        ▼                      │
│                 ┌─────────────┐               │
│                 │ Select Tool  │               │
│                 │ (from registry)              │
│                 └──────┬──────┘               │
│                        │                      │
│                        ▼                      │
│                 ┌─────────────┐               │
│                 │ Execute Tool │               │
│                 └──────┬──────┘               │
│                        │                      │
│                        ▼                      │
│                 ┌─────────────┐               │
│                 │ Validate     │               │
│                 │ Result       │               │
│                 └──────┬──────┘               │
│                        │                      │
│                   ┌────┴────┐                 │
│                   │         │                 │
│              OK   ▼         ▼  FAIL          │
│              ┌────────┐  ┌──────────┐         │
│              │ Return │  │ Retry /  │         │
│              │ Result │  │ Fallback │         │
│              └────────┘  └──────────┘         │
└──────────────────────────────────────────────┘
```

### 4.3 SQL Agent Detail

```
SQL Agent Sub-Graph:
  ├── [Understand]     → Parse natural language → identify tables/columns needed
  ├── [Schema Lookup] → Retrieve table_metadata + column_metadata from DB
  ├── [Glossary Match] → Map business terms to schema entities
  ├── [SQL Writer]     → Generate parameterized SQL
  ├── [SQL Validator]  → Syntax check + injection prevention
  ├── [SQL Executor]   → Execute via Connector Manager (read-only, timeout)
  ├── [Result Check]   → Validate rows, detect empty results
  └── [Return]          → Return QueryResult to Supervisor

  Error Handling:
  ├── SQL syntax error → regenerate with corrected syntax (max 3 retries)
  ├── Timeout → simplify query (fewer joins, add LIMIT)
  ├── Empty results → return with "no data found" + suggest alternative tables
  └── Permission denied → report to supervisor for user clarification
```

### 4.4 Business Analyst Agent Detail

```
Analyst Agent Sub-Graph:
  ├── [Receive]        → Get QueryResult from SQL Agent
  ├── [Profile]        → Statistical summary (mean, median, std, percentiles)
  ├── [Trend Analysis] → Detect trends (increasing, decreasing, volatile)
  ├── [Anomaly Detect] → Identify outliers using IQR / Z-score / isolation forest
  ├── [Correlation]    → Find correlated metrics across data
  ├── [Segmentation]   → Group/segment data by dimensions
  └── [Return]         → Return Analysis object with findings

  Output:
    Analysis:
      summary: str
      trends: list[TrendFinding]
      anomalies: list[AnomalyFinding]
      correlations: list[CorrelationFinding]
      segments: list[Segment]
      confidence: float
```

### 4.5 Python Analysis Agent Detail

```
Python Agent Sub-Graph:
  ├── [Receive]        → Get analysis request + data
  ├── [Code Generate]  → LLM generates Python code for the analysis
  ├── [Code Validate]  → Security check (no network, no file system, sandboxed)
  ├── [Execute]        → Run in sandboxed environment (Docker / restricted exec)
  ├── [Result Parse]   → Extract results from execution output
  └── [Return]         → Return PythonResult to Supervisor

  Use Cases:
  ├── Time-series forecasting (ARIMA, Prophet, exponential smoothing)
  ├── Regression analysis (linear, logistic, polynomial)
  ├── Clustering (k-means, DBSCAN)
  ├── Custom metric calculations
  └── Statistical tests (t-test, chi-square, ANOVA)

  Security:
  ├── Sandboxed execution (no network access, no file system writes)
  ├── Memory limit (512MB)
  ├── CPU timeout (30 seconds)
  ├── Allowed libraries: pandas, numpy, scipy, scikit-learn, statsmodels
  └── No imports outside whitelist
```

### 4.6 Visualization Agent Detail

```
Visualization Agent Sub-Graph:
  ├── [Receive]        → Get data + analysis from Supervisor
  ├── [Chart Recommend]→ Determine best chart type for data shape
  ├── [Generate Spec]  → Produce JSON chart specification
  ├── [Validate]       → Ensure spec is renderable by frontend
  └── [Return]         → Return ChartSpec to Supervisor

  Chart Types:
  line, bar, area, pie, scatter, heatmap, funnel, table, kpi, gauge, treemap

  Output:
    ChartSpec:
      type: str
      title: str
      data: list[dict]
      config: dict          # axis labels, colors, annotations
      insights: list[str]   # AI-generated annotations on the chart
```

### 4.7 Reporting Agent Detail

```
Reporting Agent Sub-Graph:
  ├── [Receive]        → Get analysis + charts + recommendations
  ├── [Compose]        → Generate narrative structure
  │    ├── Executive Summary
  │    ├── Key Findings
  │    ├── Detailed Analysis (with chart references)
  │    ├── Recommendations
  │    └── Appendix (methodology, data sources)
  ├── [Export]        → Convert to requested format
  │    ├── PDF  → WeasyPrint / ReportLab
  │    ├── Excel → openpyxl
  │    ├── PPT  → python-pptx
  │    └── Email → HTML template
  ├── [Upload]        → Store in Supabase Storage
  └── [Return]        → Return Report to Supervisor
```

### 4.8 Recommendation Agent Detail

```
Recommendation Agent Sub-Graph:
  ├── [Receive]        → Get analysis + org context
  ├── [Knowledge Search] → Search org knowledge base for relevant strategies
  ├── [Benchmark]     → Compare metrics against industry benchmarks (if available)
  ├── [Generate]       → Produce prioritized, actionable recommendations
  ├── [Validate]       → Ensure each recommendation is specific + actionable
  └── [Return]         → Return list[Recommendation]

  Output:
    Recommendation:
      title: str
      description: str
      priority: enum (high, medium, low)
      expected_impact: str
      timeframe: str        # immediate, short-term, long-term
      confidence: float
      supporting_data: str   # reference to analysis that supports this
```

### 4.9 Knowledge Agent Detail

```
Knowledge Agent Sub-Graph:
  ├── [Receive]        → Get query + org context
  ├── [Glossary Lookup]→ Check business glossary for term definitions
  ├── [Semantic Search]→ Vector search across org knowledge base
  ├── [Web Search]     → External search (optional, if enabled)
  ├── [Synthesize]     → Combine sources into coherent answer
  └── [Return]         → Return KnowledgeResult

  Output:
    KnowledgeResult:
      answer: str
      sources: list[Source]
      confidence: float
      related_terms: list[str]
```

### 4.10 File Processing Agent Detail

```
File Processing Agent Sub-Graph:
  ├── [Receive]        → Get file_id
  ├── [Download]       → Retrieve file from Supabase Storage
  ├── [Detect Type]    → Determine file type (CSV, Excel, PDF, JSON, image)
  ├── [Parse]         → Extract structured data
  │    ├── CSV   → pandas.read_csv → columns, dtypes, sample rows
  │    ├── Excel → pandas.read_excel → sheets, columns, dtypes
  │    ├── PDF   → pdfplumber → text, tables, metadata
  │    ├── JSON  → json.loads → schema inference
  │    └── Image → OCR (tesseract) → extracted text
  ├── [Profile]       → Statistical summary of parsed data
  ├── [Register]       → Create virtual data_source + schema metadata
  └── [Return]         → Return FileAnalysisResult
```

---

## 5. Tool Registry

The Tool Registry is a central catalog of all capabilities available to the AI agents. Every tool is a self-contained, reusable unit with a defined input/output schema. Agents request tools through the Tool Router; tools are never called directly.

### 5.1 Tool Interface

```
Tool:
  name: str                    # Unique identifier (e.g., "sql_executor")
  display_name: str            # Human-readable name
  description: str             # What the tool does (used by Decision Engine)
  category: enum               # data, analysis, visualization, export, communication, search
  input_schema: JSONSchema     # Pydantic model for input validation
  output_schema: JSONSchema    # Pydantic model for output validation
  required_capabilities: list[str]  # Which agents can use this tool
  timeout_s: int               # Execution timeout
  retry_policy: RetryPolicy     # Max retries, backoff strategy
  is_async: bool               # Whether execution is async
  rate_limit: Optional[int]    # Max calls per minute (per org)
```

### 5.2 Registered Tools

#### Data Tools

| Tool Name | Description | Input | Output | Used By |
|---|---|---|---|---|
| `sql_writer` | Generate SQL from natural language + schema metadata | question, schema_metadata | SQL string | SQL Agent |
| `sql_executor` | Execute SQL against a customer data source | data_source_id, query, limit | QueryResult (rows, columns, metadata) | SQL Agent |
| `sql_validator` | Validate SQL syntax and safety | query, dialect | ValidationResult | SQL Agent |
| `schema_discoverer` | Discover tables and columns in a data source | data_source_id | SchemaMetadata | SQL Agent, Knowledge Agent |
| `csv_parser` | Parse CSV file into structured data | file_id | ParsedData (columns, rows, stats) | File Processing Agent |
| `excel_parser` | Parse Excel file (multi-sheet) | file_id | ParsedData (sheets, columns, rows) | File Processing Agent |
| `pdf_parser` | Extract text and tables from PDF | file_id | ParsedData (text, tables, metadata) | File Processing Agent |
| `json_parser` | Parse JSON file with schema inference | file_id | ParsedData (schema, data) | File Processing Agent |
| `image_ocr` | Extract text from images via OCR | file_id | ExtractedText | File Processing Agent |

#### Analysis Tools

| Tool Name | Description | Input | Output | Used By |
|---|---|---|---|---|
| `python_executor` | Run Python code in sandboxed environment | code, data | ExecutionResult (output, plots, errors) | Python Analysis Agent |
| `forecast_model` | Time-series forecasting | data, horizon, model_type | Forecast (values, confidence_intervals) | Python Analysis Agent |
| `regression_analysis` | Run regression models | data, target, features | RegressionResult (coefficients, r2, p-values) | Python Analysis Agent |
| `anomaly_detector` | Detect anomalies in metric data | data, sensitivity | list[Anomaly] | Business Analyst Agent |
| `trend_analyzer` | Analyze trends in time-series data | data, granularity | TrendResult (direction, slope, segments) | Business Analyst Agent |
| `statistical_summary` | Generate statistical profile of data | data | StatsSummary (mean, median, std, percentiles) | Business Analyst Agent |
| `correlation_analyzer` | Find correlations between metrics | data, columns | list[Correlation] | Business Analyst Agent |

#### Visualization Tools

| Tool Name | Description | Input | Output | Used By |
|---|---|---|---|---|
| `chart_generator` | Generate chart specification JSON | data, chart_type, config | ChartSpec | Visualization Agent |
| `chart_recommender` | Recommend best chart type for data | data, intent | ChartRecommendation | Visualization Agent |
| `dashboard_builder` | Compose multi-widget dashboard | widgets, layout | DashboardSpec | Visualization Agent |

#### Export Tools

| Tool Name | Description | Input | Output | Used By |
|---|---|---|---|---|
| `pdf_exporter` | Export report to PDF | report_content, template | FileRef (storage_path) | Reporting Agent |
| `excel_exporter` | Export data to Excel | data, sheets, formatting | FileRef | Reporting Agent |
| `ppt_exporter` | Export presentation to PowerPoint | slides, template | FileRef | Reporting Agent |
| `email_sender` | Send email with optional attachment | to, subject, body, attachments | SendResult | Reporting Agent, Notification Service |
| `storage_upload` | Upload file to Supabase Storage | file_bytes, path, bucket | StorageRef | All agents |

#### Search & Knowledge Tools

| Tool Name | Description | Input | Output | Used By |
|---|---|---|---|---|
| `knowledge_search` | Semantic search across org knowledge base | query, org_id | list[KnowledgeHit] | Knowledge Agent, Recommendation Agent |
| `glossary_lookup` | Look up business term definitions | term, org_id | GlossaryEntry | SQL Agent, Knowledge Agent |
| `semantic_search` | Vector search across embeddings | query_embedding, org_id, source_type | list[SearchHit] | Knowledge Agent |
| `web_search` | External web search (optional) | query | list[WebResult] | Knowledge Agent |
| `best_practices_lookup` | Look up industry best practices | domain, metric | list[BestPractice] | Recommendation Agent |
| `benchmark_comparator` | Compare metrics to industry benchmarks | metric, value, industry | BenchmarkResult | Recommendation Agent |

#### Integration Tools (Optional, via n8n)

| Tool Name | Description | Input | Output | Used By |
|---|---|---|---|---|
| `n8n_trigger` | Trigger an n8n workflow | workflow_id, payload | WorkflowRunRef | Automation Service only |
| `rest_api_call` | Call an external REST API | url, method, headers, body | APIResponse | Any agent (with permission) |
| `slack_notify` | Send Slack notification | channel, message | SendResult | Notification Service |
| `webhook_dispatch` | Dispatch webhook to external system | url, payload | DispatchResult | Automation Service |

### 5.3 Tool Registration Flow

```
1. At application startup, all tools are registered in the Tool Registry
2. Each tool declares:
   - Its input/output schema
   - Which agents are permitted to use it
   - Rate limits and timeout
3. The Decision Engine reads the registry to match sub-tasks → agents → tools
4. The Tool Router validates inputs against schemas before execution
5. Every tool call is logged to the `tool_calls` table with:
   - agent_run_id, tool_name, input, output, status, latency, error
```

---

## 6. Folder Structure

```
lumina-backend/
│
├── docker-compose.yml
├── Dockerfile
├── pyproject.toml
├── .env.example
├── alembic.ini
│
├── alembic/                          # Database migrations
│   ├── versions/
│   └── env.py
│
├── src/
│   ├── main.py                       # FastAPI app factory, middleware, startup
│   │
│   ├── core/                         # Cross-cutting concerns
│   │   ├── config.py                 # Settings (pydantic-settings)
│   │   ├── security.py               # JWT validation, API key hashing
│   │   ├── exceptions.py             # Domain exceptions
│   │   ├── middleware.py             # Rate limiting, tenant resolution, request ID
│   │   ├── logging.py                # Structured logging (structlog)
│   │   └── tracing.py                # OpenTelemetry setup
│   │
│   ├── api/                          # API Layer — thin controllers
│   │   ├── v1/
│   │   │   ├── router.py             # Aggregates all routers
│   │   │   ├── auth.py
│   │   │   ├── chat.py
│   │   │   ├── messages.py
│   │   │   ├── reports.py
│   │   │   ├── files.py
│   │   │   ├── sql.py
│   │   │   ├── dashboards.py
│   │   │   ├── data_sources.py
│   │   │   ├── automations.py        # Optional n8n integration
│   │   │   ├── organizations.py
│   │   │   ├── settings.py
│   │   │   ├── insights.py
│   │   │   ├── team.py
│   │   │   └── api_keys.py
│   │   └── deps.py                   # Dependency injection (current_user, current_org)
│   │
│   ├── services/                    # Business logic layer
│   │   ├── auth_service.py
│   │   ├── conversation_service.py
│   │   ├── memory_service.py
│   │   ├── connector_manager.py
│   │   ├── report_engine.py
│   │   ├── file_service.py
│   │   ├── audit_service.py
│   │   ├── notification_service.py
│   │   ├── settings_service.py
│   │   └── automation_service.py    # Optional n8n integration only
│   │
│   ├── orchestrator/                 # LangGraph Supervisor Agent (CORE)
│   │   ├── supervisor.py            # Supervisor graph definition + compilation
│   │   ├── state.py                  # SupervisorState TypedDict
│   │   │
│   │   ├── nodes/                    # Supervisor-level nodes
│   │   │   ├── planner.py
│   │   │   ├── reasoner.py
│   │   │   ├── memory_manager.py
│   │   │   ├── reflection.py
│   │   │   ├── decision_engine.py
│   │   │   ├── tool_router.py
│   │   │   └── error_recovery.py
│   │   │
│   │   ├── agents/                   # Specialized AI agents (sub-graphs)
│   │   │   ├── base_agent.py         # Abstract agent interface
│   │   │   ├── sql_agent/
│   │   │   │   ├── graph.py          # SQL agent sub-graph
│   │   │   │   └── nodes.py          # Understand, SchemaLookup, SQLWrite, Execute, Validate
│   │   │   ├── analyst_agent/
│   │   │   │   ├── graph.py
│   │   │   │   └── nodes.py          # Profile, Trend, Anomaly, Correlation, Segment
│   │   │   ├── python_agent/
│   │   │   │   ├── graph.py
│   │   │   │   └── nodes.py          # CodeGen, Validate, Execute, Parse
│   │   │   ├── visualization_agent/
│   │   │   │   ├── graph.py
│   │   │   │   └── nodes.py          # Recommend, Generate, Validate
│   │   │   ├── reporting_agent/
│   │   │   │   ├── graph.py
│   │   │   │   └── nodes.py          # Compose, Export, Upload
│   │   │   ├── recommendation_agent/
│   │   │   │   ├── graph.py
│   │   │   │   └── nodes.py          # KnowledgeSearch, Benchmark, Generate, Validate
│   │   │   ├── knowledge_agent/
│   │   │   │   ├── graph.py
│   │   │   │   └── nodes.py          # Glossary, SemanticSearch, WebSearch, Synthesize
│   │   │   └── file_agent/
│   │   │       ├── graph.py
│   │   │       └── nodes.py          # Download, Detect, Parse, Profile, Register
│   │   │
│   │   └── tools/                    # Tool Registry + tool implementations
│   │       ├── registry.py           # Central registry: register, lookup, validate
│   │       ├── base_tool.py          # Abstract tool interface
│   │       ├── data/                 # Data tools
│   │       │   ├── sql_writer.py
│   │       │   ├── sql_executor.py
│   │       │   ├── sql_validator.py
│   │       │   ├── schema_discoverer.py
│   │       │   ├── csv_parser.py
│   │       │   ├── excel_parser.py
│   │       │   ├── pdf_parser.py
│   │       │   ├── json_parser.py
│   │       │   └── image_ocr.py
│   │       ├── analysis/             # Analysis tools
│   │       │   ├── python_executor.py
│   │       │   ├── forecast_model.py
│   │       │   ├── regression_analysis.py
│   │       │   ├── anomaly_detector.py
│   │       │   ├── trend_analyzer.py
│   │       │   ├── statistical_summary.py
│   │       │   └── correlation_analyzer.py
│   │       ├── visualization/        # Visualization tools
│   │       │   ├── chart_generator.py
│   │       │   ├── chart_recommender.py
│   │       │   └── dashboard_builder.py
│   │       ├── export/               # Export tools
│   │       │   ├── pdf_exporter.py
│   │       │   ├── excel_exporter.py
│   │       │   ├── ppt_exporter.py
│   │       │   ├── email_sender.py
│   │       │   └── storage_upload.py
│   │       ├── search/               # Search & knowledge tools
│   │       │   ├── knowledge_search.py
│   │       │   ├── glossary_lookup.py
│   │       │   ├── semantic_search.py
│   │       │   ├── web_search.py
│   │       │   ├── best_practices_lookup.py
│   │       │   └── benchmark_comparator.py
│   │       └── integration/          # Optional integration tools
│   │           ├── n8n_trigger.py
│   │           ├── rest_api_call.py
│   │           ├── slack_notify.py
│   │           └── webhook_dispatch.py
│   │
│   ├── connectors/                   # Data source connectors
│   │   ├── base.py                   # AbstractConnector interface
│   │   ├── postgres.py
│   │   ├── mysql.py
│   │   ├── sqlserver.py
│   │   ├── snowflake.py
│   │   ├── bigquery.py
│   │   ├── redshift.py
│   │   ├── oracle.py
│   │   ├── sqlite.py
│   │   ├── csv_connector.py
│   │   ├── excel_connector.py
│   │   └── rest_api.py
│   │
│   ├── models/                       # SQLAlchemy / Pydantic models
│   │   ├── database.py               # DB session, engine
│   │   ├── orm/                      # ORM models (table definitions)
│   │   │   ├── organization.py
│   │   │   ├── user.py
│   │   │   ├── conversation.py
│   │   │   ├── message.py
│   │   │   ├── agent_run.py
│   │   │   ├── agent_step.py
│   │   │   ├── tool_call.py
│   │   │   ├── data_source.py
│   │   │   ├── report.py
│   │   │   ├── file.py
│   │   │   └── ...
│   │   └── schemas/                  # Pydantic request/response schemas
│   │       ├── auth.py
│   │       ├── chat.py
│   │       ├── report.py
│   │       ├── file.py
│   │       └── ...
│   │
│   ├── repositories/                 # Data access layer
│   │   ├── base.py                   # Generic CRUD repository
│   │   ├── conversation_repo.py
│   │   ├── message_repo.py
│   │   ├── data_source_repo.py
│   │   └── ...
│   │
│   ├── tasks/                        # Background tasks
│   │   ├── schema_sync.py
│   │   ├── report_generation.py
│   │   ├── scheduled_reports.py      # Uses LangGraph, NOT n8n
│   │   ├── anomaly_scan.py           # Uses LangGraph, NOT n8n
│   │   └── metadata_refresh.py
│   │
│   └── utils/
│       ├── crypto.py                 # Encryption helpers
│       ├── parsing.py               # File parsing utilities
│       └── rate_limiter.py
│
├── tests/
│   ├── unit/
│   │   ├── orchestrator/             # Supervisor + agent tests
│   │   ├── tools/                    # Tool tests
│   │   └── services/
│   ├── integration/
│   └── e2e/
│
├── n8n/                              # Optional n8n workflow definitions
│   ├── slack_notification.json       # External notification routing only
│   └── google_sheets_export.json     # Third-party integration only
│
├── docker/
│   ├── Dockerfile.api
│   ├── Dockerfile.worker
│   └── n8n/                          # Optional n8n container
│
└── docs/
    ├── architecture.md               # This document
    ├── api-spec.yaml                 # OpenAPI 3.1 spec
    └── runbooks/
```

---

## 7. Database Schema

### 7.1 Design Principles

- **Multi-tenancy via `organization_id`** on every tenant-scoped table.
- **Row Level Security (RLS)** on every table — policies enforce `auth.uid() → memberships → organization_id` chain.
- **No cross-tenant access** is possible even with raw SQL access.
- **Schema metadata is dynamic** — the platform never assumes a fixed customer schema.
- **Encryption** — connection credentials stored encrypted via `pgcrypto`.
- **Audit trail** — append-only `audit_logs` table with immutable policy.
- **LangGraph execution tracking** — `agent_runs`, `agent_steps`, and `tool_calls` capture the full supervisor + agent execution trace.

### 7.2 Entity Relationship Overview

```
organizations ──┬── memberships ──── users
                │
                ├── conversations ──┬── messages
                │                    └── agent_runs ──┬── agent_steps
                │                                    └── tool_calls
                ├── data_sources ──┬── database_connections
                │                  ├── schemas
                │                  │    └── table_metadata
                │                  │         └── column_metadata
                │                  └── files
                ├── reports
                ├── dashboards ──── dashboard_widgets
                ├── business_glossary
                ├── knowledge_base ── embeddings
                ├── metrics
                ├── automations              # Optional n8n triggers
                ├── workflow_runs            # Optional n8n execution tracking
                ├── scheduled_jobs           # LangGraph-managed scheduling
                ├── notifications
                ├── insights
                ├── audit_logs
                ├── api_keys
                └── settings
```

### 7.3 Core Tables — Multi-Tenancy

```sql
-- ============================================================
-- ORGANIZATIONS (Tenants)
-- ============================================================
CREATE TABLE organizations (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name            TEXT NOT NULL,
    slug            TEXT NOT NULL UNIQUE,
    plan            TEXT NOT NULL DEFAULT 'starter'
                    CHECK (plan IN ('starter', 'growth', 'enterprise')),
    status          TEXT NOT NULL DEFAULT 'active'
                    CHECK (status IN ('active', 'suspended', 'deleted')),
    settings        JSONB NOT NULL DEFAULT '{}',
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ============================================================
-- USERS (Managed by Supabase Auth — auth.users)
-- ============================================================
CREATE TABLE users (
    id              UUID PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
    email           TEXT NOT NULL,
    full_name       TEXT,
    avatar_url      TEXT,
    default_org_id  UUID REFERENCES organizations(id),
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ============================================================
-- ROLES
-- ============================================================
CREATE TABLE roles (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name            TEXT NOT NULL UNIQUE,
    permissions     JSONB NOT NULL DEFAULT '[]',
    is_system       BOOLEAN NOT NULL DEFAULT false,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

INSERT INTO roles (name, permissions, is_system) VALUES
    ('owner',  '["*"]', true),
    ('admin',  '["read","write","delete","manage_team"]', true),
    ('editor', '["read","write"]', true),
    ('viewer', '["read"]', true);

-- ============================================================
-- MEMBERSHIPS (User ↔ Organization ↔ Role)
-- ============================================================
CREATE TABLE memberships (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id         UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    role_id         UUID NOT NULL REFERENCES roles(id),
    status          TEXT NOT NULL DEFAULT 'active'
                    CHECK (status IN ('active', 'invited', 'removed')),
    invited_by      UUID REFERENCES users(id),
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (user_id, organization_id)
);
```

### 7.4 Conversation & LangGraph Execution Tables

```sql
-- ============================================================
-- CONVERSATIONS
-- ============================================================
CREATE TABLE conversations (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    user_id         UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title           TEXT NOT NULL DEFAULT 'New Conversation',
    summary         TEXT,
    status          TEXT NOT NULL DEFAULT 'active'
                    CHECK (status IN ('active', 'archived', 'deleted')),
    metadata        JSONB NOT NULL DEFAULT '{}',
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_conversations_org_user ON conversations(organization_id, user_id);

-- ============================================================
-- MESSAGES
-- ============================================================
CREATE TABLE messages (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    conversation_id UUID NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    role            TEXT NOT NULL CHECK (role IN ('user', 'assistant', 'system')),
    content         TEXT NOT NULL,
    content_type    TEXT NOT NULL DEFAULT 'text'
                    CHECK (content_type IN ('text', 'markdown', 'chart', 'table', 'report', 'error')),
    attachments     JSONB NOT NULL DEFAULT '[]',
    tool_calls      JSONB NOT NULL DEFAULT '[]',
    token_count     INTEGER DEFAULT 0,
    model_used      TEXT,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_messages_conversation ON messages(conversation_id, created_at);

-- ============================================================
-- AGENT RUNS (One per Supervisor Agent execution cycle)
-- Tracks the full LangGraph supervisor run
-- ============================================================
CREATE TABLE agent_runs (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    conversation_id UUID NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    message_id      UUID REFERENCES messages(id),
    status          TEXT NOT NULL DEFAULT 'pending'
                    CHECK (status IN ('pending','thinking','planning','dispatching',
                                      'reasoning','reflecting','replanning',
                                      'completed','error','cancelled')),
    current_node    TEXT,           -- Current LangGraph node
    current_agent   TEXT,           -- Current specialized agent (if dispatching)
    plan            JSONB NOT NULL DEFAULT '[]',
    reflection_count INTEGER DEFAULT 0,
    total_tokens    INTEGER DEFAULT 0,
    total_cost_usd  DECIMAL(10,6) DEFAULT 0,
    latency_ms      INTEGER,
    error_message   TEXT,
    started_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    completed_at    TIMESTAMPTZ
);
CREATE INDEX idx_agent_runs_org ON agent_runs(organization_id, started_at);

-- ============================================================
-- AGENT STEPS (Granular log for every supervisor node + agent sub-graph)
-- ============================================================
CREATE TABLE agent_steps (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    agent_run_id    UUID NOT NULL REFERENCES agent_runs(id) ON DELETE CASCADE,
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    node_name       TEXT NOT NULL,       -- e.g., 'planner', 'decision_engine', 'sql_agent'
    agent_name      TEXT,                -- NULL for supervisor nodes, set for agent steps
    step_order      INTEGER NOT NULL,
    input           JSONB,
    output          JSONB,
    status          TEXT NOT NULL CHECK (status IN ('running','completed','error','skipped','retried')),
    latency_ms      INTEGER,
    tokens_used     INTEGER DEFAULT 0,
    error_message   TEXT,
    retry_count     INTEGER DEFAULT 0,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_agent_steps_run ON agent_steps(agent_run_id, step_order);

-- ============================================================
-- TOOL CALLS (Every tool invocation from any agent)
-- ============================================================
CREATE TABLE tool_calls (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    agent_run_id    UUID NOT NULL REFERENCES agent_runs(id) ON DELETE CASCADE,
    agent_name      TEXT NOT NULL,       -- Which agent invoked this tool
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    tool_name       TEXT NOT NULL,       -- e.g., 'sql_executor', 'chart_generator'
    input           JSONB NOT NULL,
    output          JSONB,
    status          TEXT NOT NULL CHECK (status IN ('pending','running','completed','error','timeout')),
    latency_ms      INTEGER,
    retry_count     INTEGER DEFAULT 0,
    error_message   TEXT,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_tool_calls_org ON tool_calls(organization_id, created_at);
CREATE INDEX idx_tool_calls_run ON tool_calls(agent_run_id);
```

### 7.5 Data Source & Schema Metadata Tables

```sql
-- ============================================================
-- DATA SOURCES
-- ============================================================
CREATE TABLE data_sources (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    name            TEXT NOT NULL,
    type            TEXT NOT NULL CHECK (type IN (
                        'postgresql','mysql','sqlserver','snowflake',
                        'bigquery','redshift','oracle','sqlite',
                        'csv','excel','rest_api')),
    status          TEXT NOT NULL DEFAULT 'disconnected'
                    CHECK (status IN ('connected','disconnected','error','syncing')),
    health_checked_at TIMESTAMPTZ,
    last_error      TEXT,
    metadata        JSONB NOT NULL DEFAULT '{}',
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (organization_id, name)
);

-- ============================================================
-- DATABASE CONNECTIONS (Encrypted credentials)
-- ============================================================
CREATE TABLE database_connections (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    data_source_id  UUID NOT NULL REFERENCES data_sources(id) ON DELETE CASCADE,
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    host            TEXT,
    port            INTEGER,
    database_name   TEXT,
    username        TEXT,
    encrypted_password BYTEA,           -- AES-256-GCM encrypted
    encrypted_config    JSONB,           -- Additional encrypted params
    ssl_mode        TEXT DEFAULT 'prefer',
    read_only       BOOLEAN NOT NULL DEFAULT true,
    max_pool_size   INTEGER NOT NULL DEFAULT 5,
    query_timeout_s INTEGER NOT NULL DEFAULT 30,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ============================================================
-- SCHEMAS (Discovered database schemas)
-- ============================================================
CREATE TABLE schemas (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    data_source_id  UUID NOT NULL REFERENCES data_sources(id) ON DELETE CASCADE,
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    name            TEXT NOT NULL,
    discovered_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
    last_synced_at  TIMESTAMPTZ,
    UNIQUE (data_source_id, name)
);

-- ============================================================
-- TABLE METADATA
-- ============================================================
CREATE TABLE table_metadata (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    schema_id       UUID NOT NULL REFERENCES schemas(id) ON DELETE CASCADE,
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    name            TEXT NOT NULL,
    row_count       BIGINT,
    size_bytes      BIGINT,
    description     TEXT,
    is_view         BOOLEAN NOT NULL DEFAULT false,
    discovered_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
    last_synced_at  TIMESTAMPTZ,
    UNIQUE (schema_id, name)
);

-- ============================================================
-- COLUMN METADATA
-- ============================================================
CREATE TABLE column_metadata (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    table_id        UUID NOT NULL REFERENCES table_metadata(id) ON DELETE CASCADE,
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    name            TEXT NOT NULL,
    data_type       TEXT NOT NULL,
    is_nullable     BOOLEAN NOT NULL DEFAULT true,
    is_primary_key  BOOLEAN NOT NULL DEFAULT false,
    is_foreign_key  BOOLEAN NOT NULL DEFAULT false,
    foreign_key_ref TEXT,
    description     TEXT,
    sample_values   JSONB NOT NULL DEFAULT '[]',
    semantic_type   TEXT,            -- 'date', 'currency', 'category', 'id', 'name'
    discovered_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (table_id, name)
);
CREATE INDEX idx_column_metadata_table ON column_metadata(table_id);
```

### 7.6 Business Glossary, Knowledge & Memory

```sql
-- ============================================================
-- BUSINESS GLOSSARY
-- ============================================================
CREATE TABLE business_glossary (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    term            TEXT NOT NULL,
    definition      TEXT NOT NULL,
    mapped_table_id UUID REFERENCES table_metadata(id),
    mapped_column_id UUID REFERENCES column_metadata(id),
    synonyms        JSONB NOT NULL DEFAULT '[]',
    created_by      UUID REFERENCES users(id),
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (organization_id, term)
);

-- ============================================================
-- KNOWLEDGE BASE
-- ============================================================
CREATE TABLE knowledge_base (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    title           TEXT NOT NULL,
    content         TEXT NOT NULL,
    source_type     TEXT NOT NULL DEFAULT 'manual'
                    CHECK (source_type IN ('manual','file','url','auto_generated')),
    source_file_id  UUID,
    metadata        JSONB NOT NULL DEFAULT '{}',
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ============================================================
-- ORG MEMORY (Long-term memory managed by Memory Manager node)
-- ============================================================
CREATE TABLE org_memory (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    memory_type     TEXT NOT NULL CHECK (memory_type IN (
                        'fact','preference','pattern','insight','context')),
    content         TEXT NOT NULL,
    source_conversation_id UUID REFERENCES conversations(id),
    confidence      FLOAT NOT NULL DEFAULT 1.0,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_org_memory_org ON org_memory(organization_id, memory_type);

-- ============================================================
-- EMBEDDINGS (Vector store for semantic search)
-- Requires: CREATE EXTENSION IF NOT EXISTS vector;
-- ============================================================
CREATE TABLE embeddings (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    source_type     TEXT NOT NULL CHECK (source_type IN (
                        'knowledge','glossary','conversation','schema','file','memory')),
    source_id       UUID NOT NULL,
    chunk_text      TEXT NOT NULL,
    embedding       vector(1536),  -- OpenAI text-embedding-3-small
    metadata        JSONB NOT NULL DEFAULT '{}',
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_embeddings_org ON embeddings(organization_id);
CREATE INDEX idx_embeddings_vector ON embeddings
    USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100);
```

### 7.7 Reports, Dashboards & Files

```sql
-- ============================================================
-- REPORTS
-- ============================================================
CREATE TABLE reports (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    title           TEXT NOT NULL,
    type            TEXT NOT NULL CHECK (type IN (
                        'board_report','financial_report','operations_report',
                        'sales_report','custom')),
    status          TEXT NOT NULL DEFAULT 'draft'
                    CHECK (status IN ('draft','generating','ready','scheduled','failed')),
    content         JSONB NOT NULL DEFAULT '{}',
    storage_path    TEXT,
    file_size_bytes BIGINT,
    format          TEXT NOT NULL DEFAULT 'pdf'
                    CHECK (format IN ('pdf','excel','ppt','email','json')),
    agent_run_id    UUID REFERENCES agent_runs(id),
    created_by      UUID REFERENCES users(id),
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_reports_org ON reports(organization_id, created_at);

-- ============================================================
-- DASHBOARDS
-- ============================================================
CREATE TABLE dashboards (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    title           TEXT NOT NULL,
    description     TEXT,
    created_by      UUID REFERENCES users(id),
    is_shared       BOOLEAN NOT NULL DEFAULT false,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE dashboard_widgets (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    dashboard_id    UUID NOT NULL REFERENCES dashboards(id) ON DELETE CASCADE,
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    widget_type     TEXT NOT NULL CHECK (widget_type IN (
                        'line','bar','area','pie','scatter','heatmap',
                        'funnel','table','kpi','gauge','treemap')),
    title           TEXT NOT NULL,
    config          JSONB NOT NULL DEFAULT '{}',
    data_query      TEXT,
    position        JSONB NOT NULL DEFAULT '{}',
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ============================================================
-- FILES
-- ============================================================
CREATE TABLE files (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    uploaded_by     UUID NOT NULL REFERENCES users(id),
    filename        TEXT NOT NULL,
    original_name   TEXT NOT NULL,
    mime_type       TEXT NOT NULL,
    file_type       TEXT NOT NULL CHECK (file_type IN (
                        'csv','excel','pdf','json','image','powerpoint','other')),
    size_bytes      BIGINT NOT NULL,
    storage_path    TEXT NOT NULL,
    storage_bucket  TEXT NOT NULL DEFAULT 'lumina-files',
    status          TEXT NOT NULL DEFAULT 'uploaded'
                    CHECK (status IN ('uploaded','processing','processed','error')),
    parsed_metadata JSONB NOT NULL DEFAULT '{}',
    error_message   TEXT,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_files_org ON files(organization_id, created_at);
```

### 7.8 Metrics, Automations & Scheduling

```sql
-- ============================================================
-- METRICS
-- ============================================================
CREATE TABLE metrics (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    name            TEXT NOT NULL,
    display_name    TEXT NOT NULL,
    description     TEXT,
    sql_template    TEXT NOT NULL,
    unit            TEXT,
    aggregation     TEXT DEFAULT 'sum' CHECK (aggregation IN (
                        'sum','avg','count','min','max','median')),
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (organization_id, name)
);

-- ============================================================
-- AUTOMATIONS (Optional n8n integration for external triggers)
-- ============================================================
CREATE TABLE automations (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    name            TEXT NOT NULL,
    trigger_type    TEXT NOT NULL CHECK (trigger_type IN (
                        'schedule','anomaly_detected','threshold_breached',
                        'manual','webhook')),
    trigger_config  JSONB NOT NULL DEFAULT '{}',
    action_type     TEXT NOT NULL CHECK (action_type IN (
                        'generate_report','send_notification','run_agent',
                        'create_insight','send_slack','send_email',
                        'external_webhook')),
    action_config   JSONB NOT NULL DEFAULT '{}',
    is_enabled      BOOLEAN NOT NULL DEFAULT true,
    last_run_at     TIMESTAMPTZ,
    next_run_at     TIMESTAMPTZ,
    created_by      UUID REFERENCES users(id),
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ============================================================
-- WORKFLOW RUNS (Tracks optional n8n executions + LangGraph agent runs)
-- ============================================================
CREATE TABLE workflow_runs (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    automation_id   UUID REFERENCES automations(id),
    agent_run_id    UUID REFERENCES agent_runs(id),  -- If triggered by LangGraph
    n8n_execution_id TEXT,                           -- If triggered by n8n (optional)
    status          TEXT NOT NULL DEFAULT 'pending'
                    CHECK (status IN ('pending','running','completed','error','timeout')),
    trigger_payload JSONB,
    result_payload  JSONB,
    error_message   TEXT,
    started_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    completed_at    TIMESTAMPTZ
);

-- ============================================================
-- SCHEDULED JOBS (LangGraph-managed, NOT n8n)
-- ============================================================
CREATE TABLE scheduled_jobs (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    report_id       UUID REFERENCES reports(id),
    name            TEXT NOT NULL,
    cron_expression TEXT NOT NULL,
    timezone        TEXT NOT NULL DEFAULT 'UTC',
    recipients      JSONB NOT NULL DEFAULT '[]',
    format          TEXT NOT NULL DEFAULT 'pdf',
    last_run_at     TIMESTAMPTZ,
    next_run_at     TIMESTAMPTZ,
    is_active       BOOLEAN NOT NULL DEFAULT true,
    created_by      UUID REFERENCES users(id),
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);
```

### 7.9 Notifications, Insights & Audit

```sql
-- ============================================================
-- NOTIFICATIONS
-- ============================================================
CREATE TABLE notifications (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    user_id         UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    type            TEXT NOT NULL CHECK (type IN (
                        'insight','report_ready','anomaly_alert',
                        'automation_triggered','team_invite','system')),
    title           TEXT NOT NULL,
    body            TEXT,
    link            TEXT,
    is_read         BOOLEAN NOT NULL DEFAULT false,
    metadata        JSONB NOT NULL DEFAULT '{}',
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_notifications_user_unread ON notifications(user_id, is_read, created_at);

-- ============================================================
-- INSIGHTS (AI-detected patterns via LangGraph)
-- ============================================================
CREATE TABLE insights (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    title           TEXT NOT NULL,
    description     TEXT NOT NULL,
    severity        TEXT NOT NULL CHECK (severity IN ('critical','warning','info','positive')),
    category        TEXT NOT NULL,
    metadata        JSONB NOT NULL DEFAULT '{}',
    is_dismissed    BOOLEAN NOT NULL DEFAULT false,
    agent_run_id    UUID REFERENCES agent_runs(id),
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_insights_org ON insights(organization_id, created_at);

-- ============================================================
-- AUDIT LOGS (Append-only, immutable)
-- ============================================================
CREATE TABLE audit_logs (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    user_id         UUID REFERENCES users(id),
    action          TEXT NOT NULL,
    resource_type   TEXT NOT NULL,
    resource_id     UUID,
    details         JSONB NOT NULL DEFAULT '{}',
    ip_address      INET,
    user_agent      TEXT,
    request_id      TEXT,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_audit_logs_org ON audit_logs(organization_id, created_at);

CREATE OR REPLACE FUNCTION prevent_audit_modification()
RETURNS TRIGGER AS $$
BEGIN
    RAISE EXCEPTION 'Audit logs are immutable';
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER no_update_audit BEFORE UPDATE ON audit_logs
    FOR EACH ROW EXECUTE FUNCTION prevent_audit_modification();
CREATE TRIGGER no_delete_audit BEFORE DELETE ON audit_logs
    FOR EACH ROW EXECUTE FUNCTION prevent_audit_modification();
```

### 7.10 API Keys & Settings

```sql
-- ============================================================
-- API KEYS
-- ============================================================
CREATE TABLE api_keys (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    name            TEXT NOT NULL,
    key_prefix      TEXT NOT NULL,
    hashed_key      TEXT NOT NULL UNIQUE,
    permissions     JSONB NOT NULL DEFAULT '[]',
    last_used_at    TIMESTAMPTZ,
    expires_at      TIMESTAMPTZ,
    created_by      UUID REFERENCES users(id),
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    revoked_at      TIMESTAMPTZ
);
CREATE INDEX idx_api_keys_org ON api_keys(organization_id);

-- ============================================================
-- SETTINGS
-- ============================================================
CREATE TABLE settings (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    user_id         UUID REFERENCES users(id),
    category        TEXT NOT NULL,
    key             TEXT NOT NULL,
    value           JSONB NOT NULL,
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (organization_id, user_id, category, key)
);
```

### 7.11 Row Level Security (RLS) — Universal Pattern

```sql
-- Enable RLS on EVERY tenant-scoped table
ALTER TABLE conversations ENABLE ROW LEVEL SECURITY;
ALTER TABLE messages ENABLE ROW LEVEL SECURITY;
ALTER TABLE agent_runs ENABLE ROW LEVEL SECURITY;
ALTER TABLE agent_steps ENABLE ROW LEVEL SECURITY;
ALTER TABLE tool_calls ENABLE ROW LEVEL SECURITY;
ALTER TABLE data_sources ENABLE ROW LEVEL SECURITY;
ALTER TABLE database_connections ENABLE ROW LEVEL SECURITY;
ALTER TABLE reports ENABLE ROW LEVEL SECURITY;
ALTER TABLE files ENABLE ROW LEVEL SECURITY;
ALTER TABLE org_memory ENABLE ROW LEVEL SECURITY;
ALTER TABLE audit_logs ENABLE ROW LEVEL SECURITY;
-- ... (every tenant-scoped table)

-- ============================================================
-- RLS POLICY TEMPLATE (applied to each table)
-- ============================================================

-- SELECT: users can only read rows from their org
CREATE POLICY "select_own_org" ON conversations
    FOR SELECT TO authenticated
    USING (
        organization_id IN (
            SELECT m.organization_id
            FROM memberships m
            WHERE m.user_id = auth.uid()
              AND m.status = 'active'
        )
    );

-- INSERT: must belong to user's org
CREATE POLICY "insert_own_org" ON conversations
    FOR INSERT TO authenticated
    WITH CHECK (
        organization_id IN (
            SELECT m.organization_id
            FROM memberships m
            WHERE m.user_id = auth.uid()
              AND m.status = 'active'
        )
    );

-- UPDATE: must be in same org
CREATE POLICY "update_own_org" ON conversations
    FOR UPDATE TO authenticated
    USING (
        organization_id IN (
            SELECT m.organization_id
            FROM memberships m
            WHERE m.user_id = auth.uid()
              AND m.status = 'active'
        )
    );

-- DELETE: admins and owners only
CREATE POLICY "delete_own_org" ON conversations
    FOR DELETE TO authenticated
    USING (
        organization_id IN (
            SELECT m.organization_id
            FROM memberships m
            WHERE m.user_id = auth.uid()
              AND m.status = 'active'
              AND m.role_id IN (SELECT id FROM roles WHERE name IN ('owner', 'admin'))
        )
    );
```

---

## 8. API Specification

### 8.1 Conventions

| Convention | Value |
|---|---|
| Base URL | `https://api.lumina.ai/v1` |
| Auth | `Authorization: Bearer <supabase_jwt>` or `X-API-Key: <key>` |
| Content-Type | `application/json` |
| Streaming | `text/event-stream` (SSE) for chat responses |
| Pagination | `?page=1&limit=20` → `{ data: [], pagination: { page, limit, total, pages } }` |
| Errors | RFC 7807 Problem Details |
| Versioning | URL path (`/v1/`) |

### 8.2 Error Response Format

```json
{
  "type": "https://api.lumina.ai/errors/permission-denied",
  "title": "Permission Denied",
  "status": 403,
  "detail": "You do not have editor access to this organization.",
  "instance": "/v1/data-sources/ds_123",
  "request_id": "req_abc123"
}
```

### 8.3 Endpoints

#### Authentication

| Method | Path | Description |
|---|---|---|
| `POST` | `/auth/register` | Register new user + create org |
| `POST` | `/auth/login` | Sign in (returns JWT + refresh token) |
| `POST` | `/auth/refresh` | Refresh access token |
| `POST` | `/auth/logout` | Invalidate session |
| `POST` | `/auth/forgot-password` | Send reset email |
| `POST` | `/auth/reset-password` | Reset password with token |
| `POST` | `/auth/verify-email` | Verify email with OTP |
| `GET` | `/auth/me` | Get current user + org memberships |

**Example: POST /auth/register**

```json
// Request
{
  "email": "sarah@northwind.com",
  "password": "SecurePass123!",
  "full_name": "Sarah Chen",
  "organization_name": "Northwind Commerce"
}

// Response 201
{
  "user": {
    "id": "usr_abc123",
    "email": "sarah@northwind.com",
    "full_name": "Sarah Chen"
  },
  "organization": {
    "id": "org_xyz789",
    "name": "Northwind Commerce",
    "slug": "northwind-commerce",
    "plan": "starter"
  },
  "access_token": "eyJhbGciOi...",
  "refresh_token": "eyJhbGciOi...",
  "expires_in": 3600
}
```

---

#### Chat / Conversations

| Method | Path | Description |
|---|---|---|
| `GET` | `/chat/conversations` | List conversations (paginated) |
| `POST` | `/chat/conversations` | Create new conversation |
| `GET` | `/chat/conversations/{id}` | Get conversation with messages |
| `PATCH` | `/chat/conversations/{id}` | Update title, archive |
| `DELETE` | `/chat/conversations/{id}` | Soft delete conversation |
| `POST` | `/chat/conversations/{id}/messages` | Send message (triggers Supervisor Agent) |
| `GET` | `/chat/conversations/{id}/messages` | List messages |
| `GET` | `/chat/conversations/{id}/runs/{run_id}` | Get agent run status + steps |
| `GET` | `/chat/conversations/{id}/runs/{run_id}/steps` | Get granular agent step trace |
| `GET` | `/chat/conversations/{id}/runs/{run_id}/tool-calls` | Get all tool calls for a run |
| `POST` | `/chat/conversations/{id}/cancel` | Cancel in-progress agent run |

**Example: POST /chat/conversations/{id}/messages**

```json
// Request
{
  "content": "Why did revenue decrease this month and what should I do about it?",
  "attachments": ["file_abc123"]
}

// Response 200 (SSE stream)
event: status
data: {"step": "thinking", "message": "Understanding your question..."}

event: status
data: {"step": "planning", "message": "Decomposing into sub-tasks...", "plan": [
  {"step": 1, "description": "Query monthly revenue", "agent": "sql_agent"},
  {"step": 2, "description": "Analyze trend", "agent": "analyst_agent"},
  {"step": 3, "description": "Identify causes", "agent": "analyst_agent"},
  {"step": 4, "description": "Create visualization", "agent": "visualization_agent"},
  {"step": 5, "description": "Generate recommendations", "agent": "recommendation_agent"}
]}

event: agent_dispatch
data: {"agent": "sql_agent", "step": 1, "status": "running"}

event: tool_call
data: {"agent": "sql_agent", "tool": "sql_writer", "query": "SELECT date_trunc('month', date), SUM(amount) FROM revenue WHERE date >= $1 GROUP BY 1 ORDER BY 1"}

event: tool_call
data: {"agent": "sql_agent", "tool": "sql_executor", "rows": 12, "latency_ms": 124}

event: agent_dispatch
data: {"agent": "analyst_agent", "step": 2, "status": "running"}

event: tool_call
data: {"agent": "analyst_agent", "tool": "anomaly_detector", "anomalies": 2}

event: reflection
data: {"verdict": "pass", "confidence": 0.92, "feedback": ""}

event: chunk
data: {"content": "Revenue decreased **12.4%** this month..."}

event: chart
data: {"type": "line", "title": "Revenue Trend", "data": [...]}

event: recommendation
data: {"title": "Increase marketing spend on top-performing channels", "priority": "high"}

event: done
data: {"message_id": "msg_def456", "agent_run_id": "run_ghi789", "tokens": 3420, "reflection_count": 0}
```

**Example: GET /chat/conversations/{id}/runs/{run_id}/steps**

```json
// Response 200
{
  "data": [
    {
      "id": "step_001",
      "node_name": "memory_manager",
      "agent_name": null,
      "step_order": 1,
      "status": "completed",
      "latency_ms": 45,
      "tokens_used": 320
    },
    {
      "id": "step_002",
      "node_name": "planner",
      "agent_name": null,
      "step_order": 2,
      "status": "completed",
      "latency_ms": 890,
      "tokens_used": 450
    },
    {
      "id": "step_003",
      "node_name": "decision_engine",
      "agent_name": null,
      "step_order": 3,
      "status": "completed",
      "latency_ms": 120,
      "tokens_used": 0
    },
    {
      "id": "step_004",
      "node_name": "sql_agent",
      "agent_name": "sql_agent",
      "step_order": 4,
      "status": "completed",
      "latency_ms": 340,
      "tokens_used": 680
    },
    {
      "id": "step_005",
      "node_name": "analyst_agent",
      "agent_name": "analyst_agent",
      "step_order": 5,
      "status": "completed",
      "latency_ms": 210,
      "tokens_used": 400
    },
    {
      "id": "step_006",
      "node_name": "reasoner",
      "agent_name": null,
      "step_order": 6,
      "status": "completed",
      "latency_ms": 670,
      "tokens_used": 520
    },
    {
      "id": "step_007",
      "node_name": "reflection",
      "agent_name": null,
      "step_order": 7,
      "status": "completed",
      "latency_ms": 340,
      "tokens_used": 380
    }
  ]
}
```

---

#### Data Sources

| Method | Path | Description |
|---|---|---|
| `GET` | `/data-sources` | List data sources |
| `POST` | `/data-sources` | Register a new data source |
| `GET` | `/data-sources/{id}` | Get data source details |
| `PATCH` | `/data-sources/{id}` | Update configuration |
| `DELETE` | `/data-sources/{id}` | Remove data source |
| `POST` | `/data-sources/{id}/test` | Test connection |
| `POST` | `/data-sources/{id}/discover` | Trigger schema discovery |
| `GET` | `/data-sources/{id}/schemas` | Get discovered schemas |
| `GET` | `/data-sources/{id}/schemas/{schema_id}/tables` | Get tables in schema |
| `GET` | `/data-sources/{id}/tables/{table_id}/columns` | Get column metadata |
| `POST` | `/data-sources/{id}/sync` | Sync metadata from source |
| `GET` | `/data-sources/{id}/health` | Check connection health |

**Example: POST /data-sources**

```json
// Request
{
  "name": "Production PostgreSQL",
  "type": "postgresql",
  "config": {
    "host": "db.northwind.com",
    "port": 5432,
    "database": "production",
    "username": "lumina_readonly",
    "password": "••••••••",
    "ssl_mode": "require",
    "read_only": true
  }
}

// Response 201
{
  "id": "ds_abc123",
  "name": "Production PostgreSQL",
  "type": "postgresql",
  "status": "disconnected",
  "created_at": "2024-10-12T10:00:00Z"
}
```

---

#### SQL Workspace

| Method | Path | Description |
|---|---|---|
| `POST` | `/sql/execute` | Execute SQL on a data source |
| `POST` | `/sql/validate` | Validate SQL syntax |
| `POST` | `/sql/save` | Save a named query |
| `GET` | `/sql/saved` | List saved queries |
| `GET` | `/sql/history` | Get query execution history |

**Example: POST /sql/execute**

```json
// Request
{
  "data_source_id": "ds_abc123",
  "query": "SELECT date_trunc('month', date) as month, SUM(amount) as revenue FROM revenue GROUP BY month ORDER BY month DESC LIMIT 12;",
  "limit": 100
}

// Response 200
{
  "columns": [
    {"name": "month", "data_type": "text"},
    {"name": "revenue", "data_type": "numeric"}
  ],
  "rows": [
    {"month": "2024-07", "revenue": 1125430},
    {"month": "2024-06", "revenue": 1284500}
  ],
  "row_count": 7,
  "latency_ms": 124,
  "query_id": "q_abc123"
}
```

---

#### Reports

| Method | Path | Description |
|---|---|---|
| `GET` | `/reports` | List reports |
| `POST` | `/reports` | Generate a new report (via Reporting Agent) |
| `GET` | `/reports/{id}` | Get report details |
| `GET` | `/reports/{id}/download` | Download report file |
| `DELETE` | `/reports/{id}` | Delete report |

**Example: POST /reports**

```json
// Request
{
  "title": "Q3 2024 Board Report",
  "type": "board_report",
  "format": "pdf",
  "conversation_id": "conv_abc123",
  "include_charts": true,
  "include_recommendations": true
}

// Response 202 (async generation via LangGraph Reporting Agent)
{
  "id": "rpt_def456",
  "status": "generating",
  "agent_run_id": "run_xyz789",
  "estimated_completion": "2024-10-12T10:05:00Z"
}
```

---

#### Files

| Method | Path | Description |
|---|---|---|
| `GET` | `/files` | List uploaded files |
| `POST` | `/files/upload` | Upload file (multipart) |
| `GET` | `/files/{id}` | Get file metadata |
| `GET` | `/files/{id}/download` | Download file |
| `DELETE` | `/files/{id}` | Delete file |
| `POST` | `/files/{id}/analyze` | Trigger File Processing Agent analysis |

---

#### Dashboards

| Method | Path | Description |
|---|---|---|
| `GET` | `/dashboards` | List dashboards |
| `POST` | `/dashboards` | Create dashboard |
| `GET` | `/dashboards/{id}` | Get dashboard with widgets |
| `PATCH` | `/dashboards/{id}` | Update dashboard |
| `DELETE` | `/dashboards/{id}` | Delete dashboard |
| `POST` | `/dashboards/{id}/widgets` | Add widget |
| `PATCH` | `/dashboards/{id}/widgets/{widget_id}` | Update widget |
| `DELETE` | `/dashboards/{id}/widgets/{widget_id}` | Remove widget |

---

#### Automations (Optional n8n)

| Method | Path | Description |
|---|---|---|
| `GET` | `/automations` | List automations |
| `POST` | `/automations` | Create automation |
| `PATCH` | `/automations/{id}` | Update automation |
| `DELETE` | `/automations/{id}` | Delete automation |
| `POST` | `/automations/{id}/trigger` | Manually trigger |
| `GET` | `/automations/{id}/runs` | Get run history |
| `POST` | `/workflows/webhook/{trigger_id}` | Optional n8n webhook callback |

---

#### Organizations & Team

| Method | Path | Description |
|---|---|---|
| `GET` | `/organizations` | List user's organizations |
| `POST` | `/organizations` | Create new organization |
| `GET` | `/organizations/{id}` | Get organization details |
| `PATCH` | `/organizations/{id}` | Update organization |
| `GET` | `/organizations/{id}/members` | List members |
| `POST` | `/organizations/{id}/invite` | Invite member |
| `PATCH` | `/organizations/{id}/members/{user_id}` | Change member role |
| `DELETE` | `/organizations/{id}/members/{user_id}` | Remove member |

---

#### Settings & API Keys

| Method | Path | Description |
|---|---|---|
| `GET` | `/settings` | Get all settings (org + user) |
| `PATCH` | `/settings` | Update settings |
| `GET` | `/api-keys` | List API keys |
| `POST` | `/api-keys` | Generate new API key |
| `DELETE` | `/api-keys/{id}` | Revoke API key |

---

#### Insights

| Method | Path | Description |
|---|---|---|
| `GET` | `/insights` | List insights (filterable by severity) |
| `POST` | `/insights/{id}/dismiss` | Dismiss an insight |
| `POST` | `/insights/scan` | Trigger LangGraph anomaly scan |

---

## 9. Service Communication

### 9.1 Communication Patterns

```
┌──────────────┐     HTTP/REST      ┌──────────────┐
│  Next.js      │ ◄──────────────── ▶│  FastAPI     │
│  (Client)     │   SSE (streaming)  │  (API)       │
└──────────────┘                    └──────┬───────┘
                                           │
                          ┌────────────────┼────────────────┐
                          │                │                │
                          ▼                ▼                ▼
                   ┌──────────────┐ ┌──────────┐    ┌──────────────┐
                   │ LangGraph     │ │ Redis    │    │ Supabase     │
                   │ Supervisor    │ │ (cache/  │    │ PostgreSQL   │
                   │ Agent         │ │  queue)  │    │ + RLS        │
                   │               │ └──────────┘    └──────────────┘
                   │ ┌───────────┐ │
                   │ │ Agents    │ │
                   │ │ (sub-     │ │
                   │ │  graphs)  │ │
                   │ └─────┬─────┘ │
                   │       │       │
                   │ ┌─────▼─────┐ │
                   │ │Tool Router│ │
                   │ └─────┬─────┘ │
                   │       │       │
                   │ ┌─────▼─────┐ │
                   │ │Tool       │ │
                   │ │Registry   │ │
                   │ └───────────┘ │
                   └───────┬───────┘
                           │
              ┌────────────┼────────────┐
              │            │            │
              ▼            ▼            ▼
        ┌─────────┐ ┌───────────┐ ┌──────────┐
        │ LLM API  │ │ Customer  │ │ Supabase │
        │ (GPT-4)  │ │ DBs       │ │ Storage  │
        └─────────┘ └───────────┘ └──────────┘
                           │ (optional)
                    ┌──────┴────┐
                    │   n8n     │
                    │ (external│
                    │  integ.   │
                    │  only)    │
                    └───────────┘
```

| From → To | Pattern | Protocol | Purpose |
|---|---|---|---|
| Client → API | Sync request/response | HTTPS/REST | Standard API calls |
| API → Client | Server-Sent Events | SSE | Streaming chat responses with agent step visibility |
| API → Client | Push | Supabase Realtime (WebSocket) | Notifications, report-ready events |
| API → Supervisor | In-process function call | Python async | Dispatch user message to LangGraph |
| Supervisor → Agent | In-process sub-graph execution | Python async | Delegate sub-tasks to specialized agents |
| Agent → Tool Router | In-process function call | Python async | Request tool execution |
| Tool Router → Tool | In-process execution | Python async | Execute registered tool |
| Tool → Customer DB | Sync connection | TCP (driver) | SQL query execution |
| Tool → LLM | Sync streaming | HTTPS (SSE) | LLM inference |
| Tool → Supabase Storage | Sync | HTTPS | File upload/download |
| API → Redis | Pub/Sub + cache | RESP protocol | Caching, rate limiting, job queue |
| API → n8n (optional) | Async webhook | HTTP POST | External integrations only |
| n8n → API (optional) | Async webhook callback | HTTP POST | External workflow completion |

### 9.2 LangGraph Internal Communication

```
Conversation Service
    │
    ├── calls SupervisorAgent.run(supervisor_state)
    │
    │   ┌──────────────────────────────────────────────────────┐
    │   │  Supervisor Graph Execution                           │
    │   │                                                       │
    │   │  MemoryManager.load()                                 │
    │   │       ↓                                                │
    │   │  Planner.decompose(user_message, context)             │
    │   │       ↓                                                │
    │   │  DecisionEngine.assign_agents(plan, context)           │
    │   │       ↓                                                │
    │   │  ┌─── Agent Loop ────────────────────────────────┐     │
    │   │  │  for each step in plan:                        │     │
    │   │  │    agent = assignments[step]                   │     │
    │   │  │    result = agent.execute(step, context)       │     │
    │   │  │      └── agent internally calls ToolRouter     │     │
    │   │  │           └── ToolRouter dispatches to Tool    │     │
    │   │  │                └── Tool executes + returns     │     │
    │   │  │    agent_results[step] = result                 │     │
    │   │  └────────────────────────────────────────────────┘     │
    │   │       ↓                                                │
    │   │  Reasoner.synthesize(agent_results)                    │
    │   │       ↓                                                │
    │   │  Reflection.evaluate(combined_analysis, plan)           │
    │   │       ↓                                                │
    │   │  if reflection.verdict == "needs_more":                 │
    │   │    → loop back to Planner with feedback                 │
    │   │  else:                                                  │
    │   │    → MemoryManager.store(summary, embeddings)           │
    │   │    → return final response                               │
    │   │                                                       │
    │   │  ErrorRecovery intercepts failures at ANY node         │
    │   │  LangGraph checkpointing enables resume from last      │
    │   │  successful state on retry                             │
    │   └──────────────────────────────────────────────────────┘
    │
    ├── persists assistant message to PostgreSQL
    ├── streams SSE chunks to client (with agent step visibility)
    └── calls AuditService.log(action="message.created")
```

### 9.3 Optional n8n Integration Flow

```
n8n is ONLY used for external, scheduled integrations.
LangGraph handles ALL AI reasoning internally.

Example: "Send weekly revenue report to Slack every Monday 9am"

1. User creates automation via API
2. Automation Service stores automation in `automations` table
3. If trigger_type == 'schedule' AND action involves external system:
   a. Automation Service registers cron with n8n (optional)
   b. n8n fires at scheduled time
   c. n8n calls API webhook: POST /workflows/webhook/{trigger_id}
   d. API triggers LangGraph Supervisor to generate report
   e. LangGraph Reporting Agent generates report
   f. API returns report URL to n8n
   g. n8n sends to Slack (external integration)

4. If trigger_type == 'schedule' AND action is internal only:
   a. Scheduled Jobs worker (LangGraph-managed) fires at scheduled time
   b. LangGraph Supervisor generates report
   c. Notification Service sends in-app notification
   d. n8n is NOT involved

Key: n8n is a thin external integration layer, NOT the AI engine.
```

---

## 10. Authentication Flow

### 10.1 Registration Flow

```
┌────────┐     ┌──────────┐     ┌──────────────┐     ┌──────────┐
│ Client  │     │ FastAPI   │     │ Supabase     │     │ PostgreSQL│
│         │     │ API       │     │ Auth         │     │           │
└───┬─────┘     └────┬─────┘     └──────┬───────┘     └─────┬─────┘
    │                │                  │                   │
    │ POST /auth/register               │                   │
    │───────────────▶│                  │                   │
    │                │ signUp(email,    │                   │
    │                │   password)      │                   │
    │                │─────────────────▶│                   │
    │                │                  │                   │
    │                │  user_id         │                   │
    │                │◀─────────────────│                   │
    │                │                  │                   │
    │                │ INSERT org, user profile, membership │
    │                │─────────────────────────────────────▶│
    │                │                  │                   │
    │ {user, org,   │                  │                   │
    │  tokens}       │                  │                   │
    │◀───────────────│                  │                   │
```

### 10.2 Request Authentication

Every authenticated request follows this pipeline:

```
1. Client sends: Authorization: Bearer <jwt>
                    or X-API-Key: <api_key>
                    X-Org-Id: <org_id>     (optional)

2. FastAPI middleware:
   ├── Extract token from header
   ├── If JWT: verify with Supabase JWKS (cached)
   │   └── Extract user_id from JWT sub claim
   ├── If API Key: hash key, look up in api_keys table
   │   └── Extract org_id + permissions from key record
   ├── Resolve organization_id from X-Org-Id or default org
   ├── Verify active membership in that org
   ├── Attach to request state: { user, org_id, role, permissions }
   └── Proceed to route handler

3. Rate limiting (Redis):
   ├── Key: rate:{org_id}:{user_id}:{endpoint}
   ├── Sliding window: 50 req/min for chat, 200 req/min for reads
   └── Return 429 if exceeded
```

### 10.3 JWT Token Structure

```json
{
  "sub": "usr_abc123",
  "iss": "https://lumina.supabase.co/auth/v1",
  "aud": "authenticated",
  "exp": 1698700800,
  "iat": 1698697200,
  "role": "authenticated",
  "app_metadata": {
    "organizations": ["org_xyz789"]
  },
  "user_metadata": {
    "email": "sarah@northwind.com",
    "full_name": "Sarah Chen"
  }
}
```

---

## 11. Data Flow

### 11.1 Question-to-Answer Data Flow (LangGraph Supervisor)

```
USER: "Why did revenue decrease this month and what should I do about it?"
  │
  ▼
┌─────────────────────────────────────────────────────────────────┐
│ 1. CONVERSATION SERVICE                                          │
│    ├── Persist user message to `messages` table                 │
│    ├── Create `agent_runs` record (status=thinking)              │
│    └── Dispatch to Supervisor Agent                              │
└──────────────────┬──────────────────────────────────────────────┘
                   ▼
┌─────────────────────────────────────────────────────────────────┐
│ 2. SUPERVISOR AGENT — MEMORY MANAGER NODE                        │
│    ├── Retrieve conversation history (last 10 messages)         │
│    ├── Retrieve conversation summary                             │
│    ├── Retrieve org-level long-term memory from `org_memory`     │
│    ├── Vector search for relevant glossary terms                 │
│    ├── Vector search for relevant schema metadata                │
│    └── Vector search for relevant knowledge base entries         │
└──────────────────┬──────────────────────────────────────────────┘
                   ▼
┌─────────────────────────────────────────────────────────────────┐
│ 3. SUPERVISOR AGENT — PLANNER NODE                                │
│    Decompose into sub-tasks:                                     │
│    Step 1: "Query monthly revenue for last 12 months"            │
│    Step 2: "Analyze month-over-month trend"                      │
│    Step 3: "Identify top 3 contributing factors"                 │
│    Step 4: "Create trend visualization"                         │
│    Step 5: "Generate actionable recommendations"                 │
└──────────────────┬──────────────────────────────────────────────┘
                   ▼
┌─────────────────────────────────────────────────────────────────┐
│ 4. SUPERVISOR AGENT — DECISION ENGINE NODE                       │
│    Assign agents:                                                │
│    Step 1 → SQL Agent          (tools: sql_writer, sql_executor) │
│    Step 2 → Analyst Agent      (tools: trend_analyzer, anomaly)  │
│    Step 3 → Analyst Agent      (tools: correlation_analyzer)     │
│    Step 4 → Visualization Agent (tools: chart_generator)         │
│    Step 5 → Recommendation Agent(tools: knowledge_search)        │
└──────────────────┬──────────────────────────────────────────────┘
                   ▼
┌─────────────────────────────────────────────────────────────────┐
│ 5. AGENT EXECUTION LOOP                                          │
│                                                                  │
│    ┌─── SQL Agent (Step 1) ───────────────────────────────┐      │
│    │  Understand: "monthly revenue for last 12 months"    │      │
│    │  Schema Lookup: revenue table, date + amount columns  │      │
│    │  Glossary Match: "revenue" → revenue.amount           │      │
│    │  SQL Writer: SELECT date_trunc('month', date),        │      │
│    │               SUM(amount) FROM revenue                │      │
│    │               WHERE date >= now() - interval '12 months'│     │
│    │               GROUP BY 1 ORDER BY 1                   │      │
│    │  SQL Validator: syntax OK, no injection, read-only    │      │
│    │  SQL Executor: → Connector Manager → customer DB      │      │
│    │  Result: 12 rows of monthly revenue                   │      │
│    │  → Log to `tool_calls` table                           │      │
│    └───────────────────────────────────────────────────────┘      │
│                                                                  │
│    ┌─── Analyst Agent (Step 2) ───────────────────────────┐      │
│    │  Receive: 12 rows of revenue data                    │      │
│    │  Trend Analyzer: decreasing trend, -12.4% MoM        │      │
│    │  Anomaly Detector: current month is 2.3 std devs     │      │
│    │  → Log to `tool_calls` table                           │      │
│    └───────────────────────────────────────────────────────┘      │
│                                                                  │
│    ┌─── Analyst Agent (Step 3) ───────────────────────────┐      │
│    │  Correlation Analyzer: query marketing_spend data     │      │
│    │  SQL Agent (sub-invoked): query marketing data        │      │
│    │  Finding: marketing spend decreased 30% same month    │      │
│    │  → Log to `tool_calls` table                           │      │
│    └───────────────────────────────────────────────────────┘      │
│                                                                  │
│    ┌─── Visualization Agent (Step 4) ─────────────────────┐      │
│    │  Chart Recommender: line chart with anomaly markers   │      │
│    │  Chart Generator: { type: "line", data: [...] }       │      │
│    │  → Log to `tool_calls` table                           │      │
│    └───────────────────────────────────────────────────────┘      │
│                                                                  │
│    ┌─── Recommendation Agent (Step 5) ────────────────────┐      │
│    │  Knowledge Search: "revenue recovery strategies"     │      │
│    │  Benchmark: industry avg marketing ROI                │      │
│    │  Generate: 3 prioritized recommendations              │      │
│    │  → Log to `tool_calls` table                           │      │
│    └───────────────────────────────────────────────────────┘      │
└──────────────────┬──────────────────────────────────────────────┘
                   ▼
┌─────────────────────────────────────────────────────────────────┐
│ 6. SUPERVISOR AGENT — REASONER NODE                               │
│    Synthesize all agent outputs:                                 │
│    "Revenue decreased 12.4% due to 30% reduction in marketing    │
│     spend. The correlation coefficient is 0.87. Top 3            │
│     recommendations: 1) Restore marketing budget..."             │
└──────────────────┬──────────────────────────────────────────────┘
                   ▼
┌─────────────────────────────────────────────────────────────────┐
│ 7. SUPERVISOR AGENT — REFLECTION NODE                              │
│    Evaluate:                                                     │
│    - All 5 plan steps completed? YES                             │
│    - Numbers cross-check? YES (revenue + marketing align)       │
│    - Missing context? NO                                         │
│    - Confidence: 0.92                                            │
│    Verdict: PASS → proceed to output                              │
│    (If NEEDS_MORE → loop back to Planner with feedback)           │
└──────────────────┬──────────────────────────────────────────────┘
                   ▼
┌─────────────────────────────────────────────────────────────────┐
│ 8. SUPERVISOR AGENT — MEMORY MANAGER NODE (STORE)                 │
│    ├── Generate conversation summary                             │
│    ├── Extract key facts → store in `org_memory`                 │
│    ├── Generate embeddings → store in `embeddings`               │
│    └── Update `agent_runs` (status=completed)                    │
└──────────────────┬──────────────────────────────────────────────┘
                   ▼
┌─────────────────────────────────────────────────────────────────┐
│ 9. CONVERSATION SERVICE (RESPONSE)                                │
│    ├── Persist assistant message to `messages`                   │
│    ├── Stream response via SSE (with agent step visibility)      │
│    ├── Write to `audit_logs`                                     │
│    └── Create `insights` if anomaly detected                     │
└─────────────────────────────────────────────────────────────────┘
```

### 11.2 Schema Discovery Data Flow

```
1. User connects PostgreSQL data source
2. API stores `data_sources` + encrypted `database_connections`
3. User clicks "Discover Schema"
4. API enqueues background task (Redis queue)
5. Worker:
   ├── Connects to customer DB (read-only)
   ├── Queries information_schema.tables → stores in `table_metadata`
   ├── Queries information_schema.columns → stores in `column_metadata`
   ├── Samples 5 values per column → infers semantic types
   ├── Generates embeddings for table/column descriptions
   │   → stores in `embeddings` for semantic search
   └── Updates `data_sources.status = 'connected'`
6. API notifies client via Supabase Realtime
```

### 11.3 File Upload + Processing Data Flow

```
1. Client uploads CSV via POST /files/upload (multipart)
2. API:
   ├── Validates file type + size
   ├── Uploads to Supabase Storage
   ├── Stores metadata in `files` table (status=processing)
   └── Dispatches to File Processing Agent (via LangGraph)
3. File Processing Agent:
   ├── Downloads file from Storage (tool: storage_upload reverse)
   ├── Detects type (tool: csv_parser / excel_parser / pdf_parser)
   ├── Parses data → extracts columns, types, sample rows
   ├── Profiles data → statistical summary
   ├── Registers as virtual data_source + schema metadata
   └── Updates `files.status = processed`
4. API notifies client via Supabase Realtime
```

### 11.4 Report Generation Data Flow (LangGraph, not n8n)

```
1. User requests: "Generate Q3 board report"
2. API creates `reports` record (status=generating)
3. API dispatches to LangGraph Supervisor Agent
4. Supervisor delegates to Reporting Agent:
   ├── Retrieves conversation analysis results from prior agent_runs
   ├── Collects charts from agent_run outputs
   ├── Composes narrative (executive summary, findings, recommendations)
   ├── Exports to PDF (tool: pdf_exporter)
   ├── Uploads to Supabase Storage (tool: storage_upload)
   ├── Updates `reports` record (status=ready, storage_path set)
   └── Writes audit log
5. Client receives Supabase Realtime event → report ready
6. If scheduled: Notification Service sends to recipients
   └── Optional: n8n sends to external Slack/email (external integration only)
```

---

## 12. Deployment Architecture

### 12.1 Infrastructure Overview

```
┌─────────────────────────────────────────────────────────────┐
│                        CDN / EDGE                            │
│                   (Vercel Edge Network)                      │
└───────────────────────┬─────────────────────────────────────┘
                        │
                        ▼
┌─────────────────────────────────────────────────────────────┐
│                    FRONTEND (Vercel)                         │
│                    Next.js App                               │
│                    SSR + Static + API Routes                  │
└───────────────────────┬─────────────────────────────────────┘
                        │ HTTPS
                        ▼
┌─────────────────────────────────────────────────────────────┐
│                    API LAYER (Railway)                       │
│                    FastAPI Application                       │
│                    ┌─────────────────────────────┐           │
│                    │  Container (Docker)          │           │
│                    │  uvicorn + gunicorn          │           │
│                    │  LangGraph Supervisor        │           │
│                    │  Horizontal autoscaling      │           │
│                    │  Min: 2, Max: 10 instances    │           │
│                    └─────────────────────────────┘           │
└──────┬──────────┬──────────┬──────────────────────────────────┘
       │          │          │
       ▼          ▼          ▼
┌──────────┐ ┌──────────┐ ┌──────────────┐
│ Supabase │ │ Redis    │ │ Worker       │
│ Postgres │ │ (Upstash)│ │ (Railway)    │
│ (AWS)    │ │          │ │ LangGraph    │
│ Multi-AZ │ │ Cache +  │ │ background   │
│ Backups  │ │ Queue    │ │ tasks        │
└──────────┘ └──────────┘ └──────────────┘
       │
       ▼
┌─────────────────────────────────────────────────────────────┐
│                    SUPABASE STORAGE + REALTIME               │
│                    S3-compatible storage                     │
│                    WebSocket realtime channel                 │
└─────────────────────────────────────────────────────────────┘

OPTIONAL (not required for core AI):
┌─────────────────────────────────────────────────────────────┐
│                    n8n (Railway, optional)                   │
│                    External integrations only                │
│                    Slack, Google Sheets, email routing       │
└─────────────────────────────────────────────────────────────┘
```

### 12.2 Docker Compose (Development)

```yaml
# docker-compose.yml
version: "3.9"

services:
  api:
    build:
      context: .
      dockerfile: docker/Dockerfile.api
    ports:
      - "8000:8000"
    environment:
      - DATABASE_URL=postgresql://postgres:postgres@db:5432/lumina
      - REDIS_URL=redis://redis:6379/0
      - SUPABASE_URL=${SUPABASE_URL}
      - SUPABASE_ANON_KEY=${SUPABASE_ANON_KEY}
      - SUPABASE_SERVICE_ROLE_KEY=${SUPABASE_SERVICE_ROLE_KEY}
      - OPENAI_API_KEY=${OPENAI_API_KEY}
      - ENCRYPTION_KEY=${ENCRYPTION_KEY}
    depends_on:
      - db
      - redis

  worker:
    build:
      context: .
      dockerfile: docker/Dockerfile.worker
    environment:
      - DATABASE_URL=postgresql://postgres:postgres@db:5432/lumina
      - REDIS_URL=redis://redis:6379/0
      - SUPABASE_URL=${SUPABASE_URL}
      - SUPABASE_SERVICE_ROLE_KEY=${SUPABASE_SERVICE_ROLE_KEY}
      - OPENAI_API_KEY=${OPENAI_API_KEY}
      - ENCRYPTION_KEY=${ENCRYPTION_KEY}
    depends_on:
      - db
      - redis

  # n8n is OPTIONAL — commented out by default
  # Uncomment only for external integration testing
  # n8n:
  #   image: n8nio/n8n:latest
  #   ports:
  #     - "5678:5678"
  #   environment:
  #     - N8N_BASIC_AUTH_ACTIVE=true
  #     - N8N_BASIC_AUTH_USER=admin
  #     - N8N_BASIC_AUTH_PASSWORD=lumina
  #     - WEBHOOK_URL=http://n8n:5678/
  #   volumes:
  #     - n8n_data:/home/node/.n8n

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"

  db:
    image: postgres:16-alpine
    ports:
      - "5432:5432"
    environment:
      - POSTGRES_DB=lumina
      - POSTGRES_USER=postgres
      - POSTGRES_PASSWORD=postgres
    volumes:
      - db_data:/var/lib/postgresql/data

volumes:
  db_data:
  # n8n_data:
```

### 12.3 Production Deployment Matrix

| Component | Platform | Scaling | Notes |
|---|---|---|---|
| Next.js Frontend | Vercel | Automatic (edge) | SSR + ISR, global CDN |
| FastAPI API + LangGraph | Railway | 2–10 containers | gunicorn + uvicorn workers |
| Background Workers | Railway | 1–5 containers | LangGraph background tasks |
| PostgreSQL | Supabase (AWS) | Managed | Multi-AZ, automated backups |
| Redis | Upstash | Serverless | Cache + rate limiting + job queue |
| Supabase Storage | Supabase (S3) | Managed | Per-org bucket prefixes |
| Supabase Auth | Supabase | Managed | JWT, session management |
| Supabase Realtime | Supabase | Managed | WebSocket connections |
| LLM APIs | OpenAI / Anthropic | External | Rate-limited, cached responses |
| n8n (optional) | Railway | 1 container | External integrations only |

---

## 13. Scalability Strategy

### 13.1 Scaling Dimensions

```
                    ┌─────────────────────────┐
                    │     USERS / REQUESTS    │
                    │   (horizontal API pods)  │
                    └───────────┬─────────────┘
                                │
              ┌─────────────────┼─────────────────┐
              ▼                 ▼                  ▼
    ┌─────────────┐  ┌──────────────┐  ┌────────────────┐
    │  TENANTS    │  │  DATA VOLUME │  │  AI WORKLOAD  │
    │  (RLS +     │  │  (partitioning│ │  (queue-based  │
    │   indexing) │  │   + archival)│ │   processing)  │
    └─────────────┘  └──────────────┘  └────────────────┘
```

### 13.2 API Layer Scaling

- **Horizontal pod autoscaling** on Railway: CPU > 70% → spin new container (max 10)
- **Stateless containers**: all state in PostgreSQL + Redis, no sticky sessions
- **Connection pooling**: Supabase pooler (transaction mode), max 20 connections per pod
- **Read replicas**: route SELECT-heavy endpoints to read replicas

### 13.3 Database Scaling

| Strategy | When | Implementation |
|---|---|---|
| **Indexing** | Day 1 | Composite indexes on `(organization_id, created_at)` for every tenant-scoped table |
| **Partitioning** | > 1M rows per table | Partition `audit_logs`, `messages`, `tool_calls`, `agent_steps` by `created_at` (monthly) |
| **Archival** | > 6 months old | Move old `audit_logs`, `agent_runs`, `tool_calls`, `agent_steps` to cold storage |
| **Read replicas** | > 500 concurrent users | Supabase read replica for dashboard/report reads |
| **Connection pooling** | Always | PgBouncer transaction-mode, 200 max connections |
| **Vector index tuning** | > 100K embeddings | Rebuild IVFFlat index with appropriate `lists` parameter |

### 13.4 AI Workload Scaling (LangGraph)

```
┌─────────────────────────────────────────────────────────┐
│              LANGGRAPH REQUEST QUEUE (Redis)              │
│                                                          │
│  ┌──────┐ ┌──────┐ ┌──────┐ ┌──────┐ ┌──────┐          │
│  │ Job1 │ │ Job2 │ │ Job3 │ │ Job4 │ │ Job5 │  ...     │
│  └──┬───┘ └──┬───┘ └──┬───┘ └──┬───┘ └──┬───┘          │
└─────┼────────┼────────┼────────┼────────┼───────────────┘
      │        │        │        │        │
      ▼        ▼        ▼        ▼        ▼
┌──────────┐┌──────────┐┌──────────┐┌──────────┐
│Worker 1  ││Worker 2  ││Worker 3  ││Worker N  │
│Supervisor││Supervisor││Supervisor││Supervisor│
│+ Agents  ││+ Agents  ││+ Agents  ││+ Agents  │
└────┬─────┘└────┬─────┘└────┬─────┘└────┬─────┘
     │           │           │           │
     ▼           ▼           ▼           ▼
┌─────────────────────────────────────────────┐
│            LLM API (rate-limited)            │
└─────────────────────────────────────────────┘
```

- **Queue-based processing**: LangGraph supervisor runs enqueued in Redis, workers pull and process
- **Concurrency control**: max 5 concurrent supervisor runs per worker (avoid LLM rate limits)
- **Priority queues**: interactive chat > scheduled reports > background scans
- **Response caching**: identical questions within 5 minutes return cached response (Redis)
- **Token budgeting**: per-org monthly token limit enforced before dispatch
- **Model routing**: simple questions → GPT-4o-mini, complex analysis → GPT-4o
- **LangGraph checkpointing**: supervisor state persisted to PostgreSQL; on worker failure, another worker resumes from last checkpoint

### 13.5 Caching Strategy

| Cache Key | TTL | Store | Purpose |
|---|---|---|---|
| `schema:{org_id}:{data_source_id}` | 10 min | Redis | Schema metadata for SQL Agent |
| `glossary:{org_id}` | 30 min | Redis | Business glossary terms |
| `conversation:{conv_id}:summary` | 1 hour | Redis | Conversation memory context |
| `query_result:{hash}` | 5 min | Redis | Identical SQL query results |
| `rate:{org_id}:{user_id}` | 60s sliding | Redis | Rate limiting counters |
| `user:{user_id}:orgs` | 5 min | Redis | User's org memberships |
| `dashboard:{dashboard_id}` | 2 min | Redis | Dashboard widget data |
| `org_memory:{org_id}` | 15 min | Redis | Long-term memory for Memory Manager |

### 13.6 Rate Limiting

| Endpoint Category | Limit | Window | Scope |
|---|---|---|---|
| Chat (message send) | 50 | per minute | per user |
| SQL execute | 30 | per minute | per user |
| File upload | 10 | per minute | per user |
| Read endpoints (list/get) | 200 | per minute | per user |
| Report generation | 5 | per minute | per org |
| Schema discovery | 3 | per minute | per org |
| API key endpoints | 1000 | per minute | per key |
| LangGraph supervisor runs | 10 | concurrent | per org |

### 13.7 Observability Stack

```
┌─────────────────────────────────────────────────────────────┐
│                     OBSERVABILITY                            │
│                                                              │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐       │
│  │  LOGGING      │  │  METRICS     │  │  TRACING     │       │
│  │  (structlog)  │  │  (Prometheus)│  │  (OpenTelemetry)│   │
│  │  → Logflare   │  │  → Grafana   │  │  → Jaeger     │       │
│  └──────────────┘  └──────────────┘  └──────────────┘       │
│                                                              │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐       │
│  │  ERROR       │  │  ALERTING    │  │  HEALTH      │       │
│  │  TRACKING    │  │  (PagerDuty) │  │  CHECKS       │       │
│  │  (Sentry)    │  │              │  │  (/health)    │       │
│  └──────────────┘  └──────────────┘  └──────────────┘       │
└─────────────────────────────────────────────────────────────┘
```

**Key metrics tracked:**

- `lumina.supervisor.tokens_used` — LLM token consumption per supervisor run (histogram)
- `lumina.supervisor.latency_ms` — End-to-end supervisor latency (histogram, p50/p95/p99)
- `lumina.supervisor.node_latency_ms` — Time per supervisor node (histogram per node)
- `lumina.agent.latency_ms` — Time per specialized agent (histogram per agent)
- `lumina.tool.latency_ms` — Time per tool execution (histogram per tool)
- `lumina.supervisor.reflection_count` — Number of re-planning loops (counter)
- `lumina.supervisor.error_rate` — Supervisor failure rate (counter)
- `lumina.query.latency_ms` — Customer DB query latency (histogram)
- `lumina.queue.depth` — Redis job queue depth (gauge)

### 13.8 Retry & Failure Recovery

| Component | Retry Policy | Fallback |
|---|---|---|
| LLM API call | 3 retries, exponential backoff (1s, 2s, 4s) | Switch to fallback model |
| SQL execution | 2 retries, 5s backoff | Return cached result if available |
| Tool execution | 2 retries, 2s backoff | Alternative tool from registry |
| Agent failure | 1 retry with different agent | Skip step, note in reflection |
| Supervisor crash | LangGraph checkpoint resume | Another worker picks up from checkpoint |
| Redis operation | 1 retry, 100ms backoff | Bypass cache (degraded mode) |
| n8n webhook (optional) | 3 retries, 10s backoff | Log failure, create notification |

### 13.9 Security Checklist

| Control | Implementation |
|---|---|
| **Encryption at rest** | PostgreSQL TDE, Supabase Storage SSE-S3 |
| **Encryption in transit** | TLS 1.3 for all connections |
| **Credential storage** | AES-256-GCM via pgcrypto for DB passwords |
| **JWT validation** | Supabase JWKS endpoint, 60s cache |
| **API key storage** | bcrypt hash, display only first 12 chars |
| **RLS** | Enabled on every tenant-scoped table, 4 policies each (CRUD) |
| **SQL injection prevention** | Parameterized queries only, no string interpolation |
| **Python sandbox** | Docker-isolated execution, no network, no filesystem, library whitelist |
| **Audit trail** | Append-only, trigger-protected against UPDATE/DELETE |
| **Secrets management** | Environment variables in Railway, never in code or DB |
| **Rate limiting** | Redis sliding window, per-user + per-org |
| **CORS** | Whitelist: Vercel domain + localhost |
| **Input validation** | Pydantic schemas on every endpoint + tool input schema validation |
| **File upload validation** | MIME type whitelist, max 100MB, virus scan |
| **Read-only DB access** | All customer DB connections are read-only by default |
| **Tool permission scoping** | Each tool declares which agents can use it; Tool Router enforces |

---

## Appendix: Industry-Agnostic Design

The platform never assumes a fixed schema. The LangGraph Supervisor Agent dynamically adapts:

```
1. Customer connects their database (any of 11 supported types)
2. Schema discovery reads information_schema → stores as metadata
3. Column semantic typing infers: date, currency, category, ID, name, etc.
4. Business glossary maps plain-English terms → tables/columns
5. Memory Manager accumulates org-specific knowledge over time
6. Supervisor Agent generates SQL using discovered metadata — not hardcoded
7. Same system works for:
   ├── Finance:       transactions, accounts, ledgers
   ├── Retail:        orders, products, customers, inventory
   ├── Healthcare:    patients, visits, claims, outcomes
   ├── Manufacturing: production_lines, batches, defects, yields
   ├── Logistics:     shipments, routes, carriers, delivery_times
   ├── Marketing:     campaigns, channels, conversions, spend
   ├── SaaS:          subscriptions, mrr, churn, usage
   ├── Government:    budgets, programs, constituents, services
   ├── ESG:           emissions, energy_use, compliance, targets
   └── Insurance:     policies, claims, premiums, risk_scores
```

The Supervisor Agent's Decision Engine routes to specialized agents based on the user's intent and available schema metadata — it does not need to know the industry in advance. The business glossary provides domain context, and the Memory Manager accumulates org-specific knowledge over time, making the system smarter with each interaction.

---

*End of Architecture Document*
