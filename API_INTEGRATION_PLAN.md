# API Integration Plan — Lumina Data Specialist

Generated: 2026-07-14  
Backend: FastAPI (Python 3.11+) — `backend/app/`  
Frontend: Next.js 13.5 (React 18, TypeScript) — `frontend/project/`

---

## Executive Summary

**Current State:** The backend exposes **21 REST endpoints** across **8 routers**. The frontend is a fully built Next.js application with **13 app pages** but uses **only local mock data** (`frontend/project/lib/mock-data.ts`) — **zero live API calls** exist today.

**Integration Gap:** 100% — every frontend page needs to be wired to backend endpoints. No API client, auth context, or request/response types are shared.

**Auth Model:** Stateless JWT Bearer (HS256). Access tokens: 30 min. Refresh tokens: 7 days. Protected endpoints require `Authorization: Bearer <access_token>`.

---

## 1. Complete Backend Endpoint Inventory

| # | Method | Path | Router | Auth | Request | Response | Status |
|---|--------|------|--------|------|---------|----------|--------|
| 1 | GET | `/health` | meta | ❌ | — | `Envelope[HealthResponse]` | ✅ Works |
| 2 | GET | `/version` | meta | ❌ | — | `Envelope[VersionResponse]` | ✅ Works |
| 3 | POST | `/auth/login` | auth | ❌ | `LoginRequest` | `Envelope[TokenResponse]` | 🟡 Placeholder |
| 4 | POST | `/auth/register` | auth | ❌ | `LoginRequest` | `Envelope[TokenResponse]` | 🟡 Placeholder |
| 5 | POST | `/auth/refresh` | auth | ❌ | — | `Envelope[TokenResponse]` | 🟡 Placeholder |
| 6 | POST | `/auth/logout` | auth | ❌ | — | 204 No Content | 🟡 Placeholder |
| 7 | GET | `/organizations` | orgs | ✅ | — | `Envelope[Page[OrganizationOut]]` | 🟡 Placeholder |
| 8 | POST | `/organizations` | orgs | ✅ | `OrganizationCreate` | `Envelope[OrganizationOut]` | 🟡 Placeholder |
| 9 | GET | `/organizations/{org_id}` | orgs | ✅ | path: UUID | `Envelope[OrganizationOut]` | 🟡 Placeholder |
| 10 | DELETE | `/organizations/{org_id}` | orgs | ✅ | path: UUID | 204 No Content | 🟡 Placeholder |
| 11 | GET | `/chat/sessions` | chat | ✅ | — | `Envelope[Page[ChatSessionOut]]` | 🟡 Placeholder |
| 12 | POST | `/chat/sessions` | chat | ✅ | — | `Envelope[ChatSessionOut]` | 🟡 Placeholder |
| 13 | POST | `/chat/sessions/{session_id}/messages` | chat | ✅ | body: `SendMessageRequest{content}` | `Envelope[SendMessageResponse{answer, session_id}]` | 🟡 Placeholder |
| 14 | GET | `/reports` | reports | ✅ | — | `Envelope[Page[ReportOut]]` | 🟡 Placeholder |
| 15 | POST | `/reports` | reports | ✅ | `ReportCreate{title}` | `Envelope[ReportOut]` | 🟡 Placeholder |
| 16 | GET | `/reports/{report_id}` | reports | ✅ | path: UUID | `Envelope[ReportOut]` | 🟡 Placeholder |
| 17 | GET | `/files` | files | ✅ | — | `Envelope[Page[FileOut]]` | 🟡 Placeholder |
| 18 | POST | `/files` | files | ✅ | `multipart/form-data` (UploadFile) | `Envelope[FileOut]` | 🟡 Placeholder |
| 19 | GET | `/files/{file_id}` | files | ✅ | path: UUID | `Envelope[FileOut]` | 🟡 Placeholder |
| 20 | GET | `/dashboard/summary` | dashboard | ✅ | — | `Envelope[DashboardSummary]` | 🟡 Placeholder |
| 21 | GET | `/tools` | tools | ✅ | — | `Envelope[list[ToolInfo]]` | ✅ Works (live tool registry) |

> **Legend:** ✅ = implemented & tested, 🟡 = endpoint exists but returns placeholder/stub response.

---

## 2. Frontend Page → Backend Endpoint Mapping

| Frontend Page | Route | Current Data Source | Backend Endpoints Needed |
|---------------|-------|---------------------|--------------------------|
| **Landing** | `/` | `mock-data.ts` (features, testimonials, plans, FAQs) | None (marketing page) |
| **Login** | `/login` | Local form only | `POST /auth/login` |
| **Register** | `/register` | Local form only | `POST /auth/register` |
| **Forgot Password** | `/forgot-password` | Static UI | `POST /auth/forgot-password` *(missing backend)* |
| **Verify Email** | `/verify-email` | Static UI | `POST /auth/verify-email` *(missing backend)* |
| **Reset Password** | `/reset-password` | Static UI | `POST /auth/reset-password` *(missing backend)* |
| **Chat** | `/app/chat` | `mock-data.ts` (chatMessages, suggestedPrompts, analysisSteps) | `GET/POST /chat/sessions`, `POST /chat/sessions/{id}/messages`, `GET /tools` |
| **Dashboards** | `/app/dashboards` | `mock-data.ts` (kpiData, revenueData, segmentData, churnData, funnelData) | `GET /dashboard/summary`, `GET /reports`, `GET /chat/sessions` (for saved dashboards) |
| **Reports** | `/app/reports` | `mock-data.ts` (reports array) | `GET /reports`, `POST /reports`, `GET /reports/{id}` |
| **Data Sources** | `/app/data-sources` | `mock-data.ts` (dataSources array) | `GET /organizations`, `GET /files` (as data sources), *(missing: dedicated data-source CRUD)* |
| **Files** | `/app/files` | `mock-data.ts` (uploadedFiles array) | `GET /files`, `POST /files` (upload), `GET /files/{id}`, `DELETE /files/{id}` *(missing backend)* |
| **Insights** | `/app/insights` | `mock-data.ts` (insights array) | `GET /dashboard/summary`, `GET /chat/sessions` (AI-generated insights) |
| **SQL Workspace** | `/app/sql` | `mock-data.ts` (sqlSchema, sqlQueryHistory, sqlResults) | *(missing backend endpoints for SQL execution, schema introspection)* |
| **Automations** | `/app/automations` | `mock-data.ts` (automations array) | *(missing backend: automations CRUD, scheduling)* |
| **Scheduled Reports** | `/app/scheduled` | `mock-data.ts` (scheduledReports array) | *(missing backend: scheduled reports CRUD)* |
| **Team** | `/app/team` | `mock-data.ts` (teamMembers array) | `GET /organizations` (users), *(missing: invite, role management)* |
| **API Keys** | `/app/api-keys` | `mock-data.ts` (apiKeys array) | *(missing backend: API key management)* |
| **Integrations** | `/app/integrations` | `mock-data.ts` (integrations array) | *(missing backend: integrations catalog, OAuth flows)* |
| **Settings** | `/app/settings` | Static UI | `GET/PUT /organizations/{id}`, `PUT /auth/change-password` *(missing backend)* |

---

## 3. Missing Frontend API Calls (by page)

### Authentication Pages
| Page | Missing Calls |
|------|---------------|
| `/login` | `POST /auth/login` → store tokens, redirect to `/app/chat` |
| `/register` | `POST /auth/register` → store tokens, redirect to `/verify-email` |
| `/forgot-password` | `POST /auth/forgot-password` *(backend missing)* |
| `/verify-email` | `POST /auth/verify-email` *(backend missing)* |
| `/reset-password` | `POST /auth/reset-password` *(backend missing)* |

### Chat (`/app/chat`)
- `GET /chat/sessions` — list conversations (sidebar)
- `POST /chat/sessions` — create new session (on first message)
- `POST /chat/sessions/{session_id}/messages` — send message, stream response
- `GET /tools` — populate "Available Tools" panel (right sidebar)

### Dashboards (`/app/dashboards`)
- `GET /dashboard/summary` — KPI cards (total_sessions, total_files, total_reports, total_users)
- `GET /reports?status=ready` — list saved dashboards/reports
- `GET /chat/sessions` — list chat sessions that produced dashboards

### Reports (`/app/reports`)
- `GET /reports` — paginated list with search/filter
- `POST /reports` — create new report (trigger generation)
- `GET /reports/{id}` — fetch report content for viewing/downloading
- `DELETE /reports/{id}` *(backend missing)*

### Data Sources (`/app/data-sources`)
- `GET /organizations` — list orgs (for multi-tenant source selection)
- `GET /files` — uploaded files as data sources
- `POST /data-sources` *(backend missing — connect DB, API, etc.)*
- `PUT /data-sources/{id}` *(backend missing)*
- `DELETE /data-sources/{id}` *(backend missing)*
- `POST /data-sources/{id}/test` *(backend missing)*

### Files (`/app/files`)
- `GET /files` — paginated list with status
- `POST /files` — multipart upload (drag-drop zone)
- `GET /files/{id}` — metadata for download
- `DELETE /files/{id}` *(backend missing)*

### Insights (`/app/insights`)
- `GET /dashboard/summary` — summary stats
- `GET /chat/sessions?recent=true` — AI-generated insights from recent chats
- *(Ideal: dedicated `/insights` endpoint — backend missing)*

### SQL Workspace (`/app/sql`)
- `GET /database/schemas` *(backend missing)*
- `POST /database/query` *(backend missing — execute SQL, return results)*
- `GET /database/history` *(backend missing)*
- `POST /database/explain` *(backend missing)*

### Automations (`/app/automations`)
- `GET /automations` *(backend missing)*
- `POST /automations` *(backend missing)*
- `PUT /automations/{id}` *(backend missing)*
- `POST /automations/{id}/run` *(backend missing)*

### Scheduled Reports (`/app/scheduled`)
- `GET /scheduled-reports` *(backend missing)*
- `POST /scheduled-reports` *(backend missing)*
- `PUT /scheduled-reports/{id}` *(backend missing)*
- `DELETE /scheduled-reports/{id}` *(backend missing)*

### Team (`/app/team`)
- `GET /organizations/{id}/users` *(backend missing — org users are nested)*
- `POST /organizations/{id}/invitations` *(backend missing)*
- `PUT /organizations/{id}/users/{user_id}` *(backend missing — role change)*
- `DELETE /organizations/{id}/users/{user_id}` *(backend missing)*

### API Keys (`/app/api-keys`)
- `GET /api-keys` *(backend missing)*
- `POST /api-keys` *(backend missing)*
- `DELETE /api-keys/{id}` *(backend missing)*
- `POST /api-keys/{id}/rotate` *(backend missing)*

### Integrations (`/app/integrations`)
- `GET /integrations` *(backend missing — catalog + connection status)*
- `POST /integrations/{slug}/connect` *(backend missing — OAuth flow)*
- `DELETE /integrations/{slug}/disconnect` *(backend missing)*

### Settings (`/app/settings`)
- `GET /organizations/{id}` — current org settings
- `PUT /organizations/{id}` — update org name, plan
- `PUT /auth/change-password` *(backend missing)*
- `PUT /auth/me` *(backend missing — update profile)*
- `GET /auth/sessions` *(backend missing — active sessions)*
- `DELETE /auth/sessions/{id}` *(backend missing — revoke session)*

---

## 4. Missing Backend Endpoints (Frontend needs these)

| Category | Endpoint | Purpose |
|----------|----------|---------|
| **Auth** | `POST /auth/forgot-password` | Send reset email |
| **Auth** | `POST /auth/verify-email` | Verify email token |
| **Auth** | `POST /auth/reset-password` | Reset password with token |
| **Auth** | `PUT /auth/change-password` | Change password (authenticated) |
| **Auth** | `PUT /auth/me` | Update profile (name, avatar) |
| **Auth** | `GET /auth/sessions` | List active sessions |
| **Auth** | `DELETE /auth/sessions/{id}` | Revoke session |
| **Data Sources** | `GET /data-sources` | List connected sources |
| **Data Sources** | `POST /data-sources` | Connect new source (DB, API, file) |
| **Data Sources** | `PUT /data-sources/{id}` | Update source config |
| **Data Sources** | `DELETE /data-sources/{id}` | Disconnect source |
| **Data Sources** | `POST /data-sources/{id}/test` | Test connection |
| **Data Sources** | `GET /data-sources/{id}/schema` | Introspect schema |
| **Files** | `DELETE /files/{id}` | Delete uploaded file |
| **Files** | `GET /files/{id}/download` | Stream file content |
| **Reports** | `DELETE /reports/{id}` | Delete report |
| **Reports** | `POST /reports/{id}/regenerate` | Re-run report generation |
| **Reports** | `GET /reports/{id}/download` | Download PDF/Excel |
| **Insights** | `GET /insights` | AI-detected insights (paginated) |
| **Insights** | `POST /insights/{id}/dismiss` | Dismiss insight |
| **SQL** | `GET /database/schemas` | List schemas/tables/columns |
| **SQL** | `POST /database/query` | Execute read-only SQL |
| **SQL** | `GET /database/history` | Query history |
| **SQL** | `POST /database/explain` | Explain plan |
| **Automations** | `GET /automations` | List automation rules |
| **Automations** | `POST /automations` | Create automation |
| **Automations** | `PUT /automations/{id}` | Update automation |
| **Automations** | `DELETE /automations/{id}` | Delete automation |
| **Automations** | `POST /automations/{id}/run` | Manual trigger |
| **Scheduled Reports** | `GET /scheduled-reports` | List schedules |
| **Scheduled Reports** | `POST /scheduled-reports` | Create schedule |
| **Scheduled Reports** | `PUT /scheduled-reports/{id}` | Update schedule |
| **Scheduled Reports** | `DELETE /scheduled-reports/{id}` | Delete schedule |
| **Team** | `GET /organizations/{id}/users` | List org members |
| **Team** | `POST /organizations/{id}/invitations` | Invite user |
| **Team** | `PUT /organizations/{id}/users/{user_id}` | Change role |
| **Team** | `DELETE /organizations/{id}/users/{user_id}` | Remove member |
| **Team** | `POST /organizations/{id}/invitations/{token}/accept` | Accept invite |
| **API Keys** | `GET /api-keys` | List API keys |
| **API Keys** | `POST /api-keys` | Create API key |
| **API Keys** | `DELETE /api-keys/{id}` | Revoke API key |
| **API Keys** | `POST /api-keys/{id}/rotate` | Rotate secret |
| **Integrations** | `GET /integrations` | Catalog + connection status |
| **Integrations** | `GET /integrations/{slug}/oauth/url` | Start OAuth flow |
| **Integrations** | `GET /integrations/{slug}/oauth/callback` | OAuth callback |
| **Integrations** | `DELETE /integrations/{slug}` | Disconnect |
| **Settings** | `GET /organizations/{id}/billing` | Billing info |
| **Settings** | `POST /organizations/{id}/billing/portal` | Stripe billing portal |

---

## 5. Authentication Flow

### Current Backend Implementation
```
POST /auth/login (email, password)
  → Verify bcrypt hash
  → Create access JWT (30 min) + refresh JWT (7 days)
  → Return TokenResponse {access_token, refresh_token, expires_in}

Authorization Header: Bearer <access_token>
  → get_current_principal() decodes JWT
  → Returns Principal {user_id, organization_id, role}
  → Seeds contextvars for tenant scoping

POST /auth/refresh
  → Validate refresh token (type="refresh")
  → Issue new access token

POST /auth/logout
  → (Placeholder) Should: revoke refresh token, add to blocklist
```

### Frontend Integration Required
1. **Auth Context/Provider** — React Context holding `{user, tokens, isAuthenticated}`
2. **Token Storage** — `localStorage` (access) + `httpOnly cookie` (refresh) or both in `localStorage` with CSRF protection
3. **Axios/Fetch Interceptor** — Auto-attach `Authorization: Bearer <access>`; on 401 → call `/auth/refresh` → retry once
4. **Route Guards** — Next.js middleware (`middleware.ts`) to protect `/app/*` routes
5. **Login/Register Forms** — Submit to backend, store tokens, redirect to `/app/chat`
6. **Auto-refresh** — Background timer to refresh access token before expiry

### Missing Backend for Production Auth
- Refresh token rotation & blocklist (Redis)
- Email verification flow
- Password reset flow
- Rate limiting on auth endpoints
- Device/session management

---

## 6. File Upload Flow

### Backend (`POST /files`)
```
Request: multipart/form-data
  - file: UploadFile (filename, content_type, file stream)

Current: Placeholder returns Envelope[FileOut] with message only
Target: 
  1. Validate file type (CSV, Excel, PDF, JSON) & size (<100MB)
  2. Generate storage_key (UUID + sanitized filename)
  3. Upload to object storage (S3/GCS/Azure Blob)
  4. Persist File record: {organization_id, user_id, filename, storage_key, content_type, size_bytes}
  5. Return FileOut metadata
```

### Frontend (`/app/files`)
- Drag-drop zone + "Browse Files" button
- Show upload progress (needs `onUploadProgress` from axios)
- On success: append to files table, show "Processed" status
- Download button → `GET /files/{id}/download` *(missing backend)*
- Delete button → `DELETE /files/{id}` *(missing backend)*

### Missing Backend
- `GET /files/{id}/download` — stream file from object storage
- `DELETE /files/{id}` — delete from storage + DB
- Async processing pipeline (Celery/background tasks) for CSV/Excel parsing, PDF text extraction

---

## 7. Chat Flow

### Backend (`/chat/*`)
```
GET /chat/sessions
  → List ChatSession for principal's organization (paginated)

POST /chat/sessions
  → Create ChatSession {organization_id, user_id, title}

POST /chat/sessions/{session_id}/messages
  → Request: SendMessageRequest {content: string}
  → Service: ChatService.send_message() 
     → calls agents.data_agent.run_agent(message, org_id, user_id, session_id)
  → Response: SendMessageResponse {answer: string, session_id: UUID}
```

### Frontend (`/app/chat`)
- **State**: `messages[]`, `input`, `isStreaming`, `currentStep` (analysis steps)
- **Right Panel**: Analysis status (7 steps: Thinking → Planning → Running SQL → Analyzing → Generating Charts → Writing Report → Completed)
- **Data Sources Used**: Shows which DBs were queried (PostgreSQL, Snowflake)
- **Suggested Prompts**: Quick-action buttons

### Integration Tasks
1. Replace `handleSend()` mock with `POST /chat/sessions/{id}/messages`
2. Implement streaming response (Server-Sent Events or chunked JSON)
3. Map backend analysis steps to frontend `analysisSteps` UI
4. Persist `session_id` — create on first message via `POST /chat/sessions`
5. Load session list on mount via `GET /chat/sessions`
6. Tool catalog: fetch `GET /tools` for right-panel "Available Tools"

### Missing Backend for Streaming
- `POST /chat/sessions/{id}/messages/stream` — SSE endpoint for token-by-token response
- WebSocket alternative for real-time agent status updates

---

## 8. Dashboard Flow

### Backend (`GET /dashboard/summary`)
```
Response: DashboardSummary {
  organization_id: UUID,
  total_sessions: int,
  total_files: int,
  total_reports: int,
  total_users: int
}
```
Currently returns all zeros (placeholder).

### Frontend (`/app/dashboards`)
- 6 KPI cards (Revenue, Customers, Retention, Churn, Growth, Forecast) — from `mock-data.ts`
- Revenue chart (AreaChart with forecast) — `revenueData`
- Segment pie chart — `segmentData`
- Churn by tier (stacked bar) — `churnData`
- Conversion funnel — `funnelData`

### Integration Tasks
1. `GET /dashboard/summary` → populate KPI cards (replace hardcoded values)
2. Need **new backend endpoints** for chart data:
   - `GET /analytics/revenue?period=30d` → time series
   - `GET /analytics/segments` → segment distribution
   - `GET /analytics/churn?period=30d` → churn by tier
   - `GET /analytics/funnel` → conversion funnel
3. Or: Leverage chat agent — "Show me revenue dashboard" → agent generates charts via PythonEngineTool
4. Date range filter → pass as query params to analytics endpoints
5. Export button → `POST /reports` with dashboard config

### Missing Backend Analytics Endpoints
| Endpoint | Purpose |
|----------|---------|
| `GET /analytics/kpis` | KPI cards (revenue, customers, retention, churn, growth, forecast) |
| `GET /analytics/revenue` | Revenue time series with forecast |
| `GET /analytics/segments` | Revenue by customer segment |
| `GET /analytics/churn` | Churn by tier over time |
| `GET /analytics/funnel` | Conversion funnel stages |
| `GET /analytics/anomalies` | Detected anomalies for insights panel |

---

## 9. Recommended Integration Order

### Phase 1: Foundation (Week 1-2) — *Unblocks everything*
| Priority | Task | Files to Create/Modify |
|----------|------|------------------------|
| P0 | **API Client Layer** | `frontend/project/lib/api/client.ts` — axios instance with interceptors, baseURL from env |
| P0 | **Auth Context + Provider** | `frontend/project/lib/auth/AuthProvider.tsx` — React Context, token storage, refresh logic |
| P0 | **Route Middleware** | `frontend/project/middleware.ts` — protect `/app/*`, redirect to `/login` |
| P0 | **TypeScript Types** | `frontend/project/lib/api/types.ts` — share with backend via OpenAPI or manual sync |
| P0 | **Login/Register Integration** | Update `/login/page.tsx`, `/register/page.tsx` to call `POST /auth/*` |
| P0 | **Backend: Implement Auth** | `backend/app/api/routers/auth.py` — wire `AuthService.login/register` to real DB |

### Phase 2: Core Data Features (Week 2-3)
| Priority | Task | Backend Endpoints |
|----------|------|-------------------|
| P1 | **Chat Integration** | `GET/POST /chat/sessions`, `POST /chat/sessions/{id}/messages` |
| P1 | **Files Upload/List** | `GET /files`, `POST /files`, `DELETE /files/{id}` |
| P1 | **Reports CRUD** | `GET /reports`, `POST /reports`, `GET /reports/{id}`, `DELETE /reports/{id}` |
| P1 | **Dashboard Summary** | `GET /dashboard/summary` (implement real counts) |
| P1 | **Tool Catalog** | `GET /tools` (already works) |

### Phase 3: Analytics & Insights (Week 3-4)
| Priority | Task | Backend Endpoints |
|----------|------|-------------------|
| P2 | **Analytics Endpoints** | New router: `analytics` with KPIs, revenue, segments, churn, funnel |
| P2 | **Insights Page** | `GET /insights` (or derive from chat sessions) |
| P2 | **Chat Streaming** | SSE endpoint for token-by-token agent response |

### Phase 4: Advanced Features (Week 4-6)
| Priority | Feature | Backend Endpoints |
|----------|---------|-------------------|
| P3 | **Data Sources** | New router: `data-sources` (CRUD, test, schema introspection) |
| P3 | **SQL Workspace** | New router: `database` (schemas, query, history, explain) |
| P3 | **Automations** | New router: `automations` (CRUD, scheduling, manual run) |
| P3 | **Scheduled Reports** | New router: `scheduled-reports` |
| P3 | **Team Management** | Extend `organizations` router with `/users`, `/invitations` |
| P3 | **API Keys** | New router: `api-keys` |
| P3 | **Integrations** | New router: `integrations` (catalog, OAuth) |
| P3 | **Settings** | Extend `auth` + `organizations` routers |

### Phase 5: Production Hardening (Week 6+)
- Refresh token rotation & Redis blocklist
- Rate limiting (auth, upload, chat)
- File processing pipeline (async)
- Audit logging
- API versioning strategy
- OpenAPI spec generation & frontend type sync
- E2E tests (Playwright/Cypress)
- Load testing

---

## 10. Technical Decisions Needed

| Decision | Options | Recommendation |
|----------|---------|----------------|
| **API Base URL** | Relative `/api` (Next.js rewrite) vs absolute `https://api.lumina.ai` | Relative with Next.js rewrites (`next.config.js`) for dev; absolute for prod |
| **Token Storage** | localStorage + httpOnly cookie vs both in localStorage | Access in memory + refresh in httpOnly cookie (best security) |
| **Streaming Chat** | SSE vs WebSocket vs chunked REST | SSE (simpler, works over HTTP/2, auto-reconnect) |
| **Type Sharing** | Manual sync vs `openapi-typescript` vs `orval` | `orval` — generates typed React Query hooks from OpenAPI |
| **State Management** | React Query (TanStack Query) vs SWR vs Redux | React Query — built-in caching, pagination, mutations |
| **Form Handling** | react-hook-form + zod (already in deps) | Continue with react-hook-form + zod |
| **File Upload** | Direct to S3 (presigned URL) vs multipart to backend | Presigned URL → upload direct to S3 → notify backend (scales better) |
| **Error Handling** | Toast notifications (sonner already in deps) | Use sonner for user-facing errors; log to Sentry |

---

## 11. File Structure for Integration

```
frontend/project/
├── lib/
│   ├── api/
│   │   ├── client.ts           # Axios instance + interceptors
│   │   ├── types.ts            # Shared TypeScript types (or generated)
│   │   ├── endpoints.ts        # API endpoint constants
│   │   └── hooks/              # React Query hooks per domain
│   │       ├── useAuth.ts
│   │       ├── useChat.ts
│   │       ├── useFiles.ts
│   │       ├── useReports.ts
│   │       ├── useDashboard.ts
│   │       └── ...
│   └── auth/
│       ├── AuthProvider.tsx    # React Context
│       ├── useAuth.ts          # Hook to access context
│       └── tokenStorage.ts     # localStorage/cookie helpers
├── middleware.ts               # Next.js route protection
└── app/
    └── (existing pages — updated to use hooks)
```

---

## 12. Backend Files to Implement/Complete

```
backend/app/
├── api/routers/
│   ├── auth.py                 # Complete login/register/refresh/logout + forgot/reset
│   ├── organizations.py        # Add /users, /invitations sub-routes
│   ├── chat.py                 # Implement send_message → agent, add streaming
│   ├── files.py                # Implement upload, add download/delete
│   ├── reports.py              # Implement CRUD, add download/regenerate
│   ├── dashboard.py            # Implement real aggregation
│   ├── analytics.py            # NEW — KPIs, charts data
│   ├── data_sources.py         # NEW — connect DB/API/file sources
│   ├── database.py             # NEW — SQL workspace
│   ├── automations.py          # NEW — automation rules
│   ├── scheduled_reports.py    # NEW — scheduling
│   ├── api_keys.py             # NEW — API key management
│   ├── integrations.py         # NEW — integration catalog + OAuth
│   └── insights.py             # NEW — AI insights
├── services/
│   ├── auth_service.py         # Real login/register logic
│   ├── chat_service.py         # Wire to agents.data_agent
│   ├── file_service.py         # S3 upload, processing pipeline
│   ├── analytics_service.py    # SQL aggregations for dashboards
│   └── ...
├── agents/                     # Already has multi-agent system — wire to chat
└── tools/                      # Already has 11 tools — exposed via GET /tools
```

---

## 13. Quick Wins (Do First)

1. **Health Check** — Frontend `GET /health` on load to verify backend connectivity
2. **Version Display** — Show `GET /version` in footer/settings
3. **Tool Catalog** — `GET /tools` already works → populate Chat right panel immediately
4. **Dashboard Summary** — `GET /dashboard/summary` → replace 4 hardcoded KPI cards
5. **Auth Smoke Test** — Wire login form → backend → token storage → protected route access

---

## Appendix: Mock Data ↔ Backend Schema Mapping

| Mock Data (frontend) | Backend Model | Backend Endpoint |
|---------------------|---------------|------------------|
| `chatMessages` | `ChatMessage` | `GET /chat/sessions/{id}/messages` |
| `suggestedPrompts` | — | Static or `GET /chat/suggested-prompts` |
| `analysisSteps` | — | Stream from agent |
| `kpiData` | Aggregated | `GET /analytics/kpis` |
| `revenueData` | `Revenue` table | `GET /analytics/revenue` |
| `segmentData` | `Customer` + `Revenue` | `GET /analytics/segments` |
| `churnData` | `ChurnEvent` | `GET /analytics/churn` |
| `funnelData` | `FunnelStep` | `GET /analytics/funnel` |
| `reports` | `Report` | `GET /reports` |
| `uploadedFiles` | `File` | `GET /files` |
| `dataSources` | — | `GET /data-sources` (new) |
| `insights` | — | `GET /insights` (new) |
| `sqlSchema` | `information_schema` | `GET /database/schemas` (new) |
| `sqlQueryHistory` | — | `GET /database/history` (new) |
| `sqlResults` | Query result | `POST /database/query` (new) |
| `automations` | — | `GET /automations` (new) |
| `scheduledReports` | — | `GET /scheduled-reports` (new) |
| `teamMembers` | `User` | `GET /organizations/{id}/users` |
| `integrations` | — | `GET /integrations` (new) |
| `apiKeys` | — | `GET /api-keys` (new) |

---

*End of API Integration Plan*