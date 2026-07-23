# Lumina Supabase Integration Architecture

## Overview

This document describes the complete architecture for integrating Supabase as the authentication and infrastructure platform for Lumina Enterprise AI Data Analyst Platform.

## Architecture Summary

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                           LUMINA PLATFORM ARCHITECTURE                        │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  ┌──────────────────┐         ┌──────────────────────────────────────────┐  │
│  │   FRONTEND       │         │            BACKEND (FastAPI)              │  │
│  │   (Next.js)      │         │                                           │  │
│  │                  │         │  ┌────────────────────────────────────┐  │  │
│  │  ┌────────────┐  │         │  │        AI & Business Logic         │  │  │
│  │  │ Supabase   │  │◄───────►│  │  • LangGraph Supervisor            │  │  │
│  │  │ JS Client  │  │  JWT    │  │  • Tool Registry                   │  │  │
│  │  │            │  │         │  │  • Capability Router               │  │  │
│  │  │ • Auth     │  │         │  │  • SQL Engine                      │  │  │
│  │  │ • Storage  │  │         │  │  • Python Engine                   │  │  │
│  │  │ • Realtime │  │         │  │  • Platform Layer                  │  │  │
│  │  └────────────┘  │         │  │  • Reports                         │  │  │
│  │                  │         │  └────────────────────────────────────┘  │  │
│  │  ┌────────────┐  │         │                    │                     │  │
│  │  │ AuthProvider│  │         │                    ▼                     │  │
│  │  │ SessionProvider│ │         │  ┌────────────────────────────────────┐  │  │
│  │  │            │  │         │  │        SUPABASE INFRASTRUCTURE       │  │  │
│  │  └────────────┘  │         │  │                                     │  │  │
│  │                  │         │  │  ┌──────────┐ ┌──────────┐ ┌───────┐ │  │  │
│  │  Protected Routes│  │         │  │   Auth   │ │PostgreSQL│ │Storage│ │  │  │
│  │  Middleware      │  │         │  │  (GoTrue)│ │ (Direct) │ │ Buckets│ │  │  │
│  │                  │  │         │  │          │ │          │ │        │ │  │  │
│  │  API Client      │  │         │  │  • Signup│ │  • Models│ │• Files │ │  │  │
│  │  (Axios + JWT)   │  │         │  │  • Login │ │  • Repos │ │• Reports│ │  │  │
│  │                  │  │         │  │  • Reset │ │  • Svc   │ │• Charts │ │  │  │
│  └──────────────────┘  │         │  │  • OAuth │ │          │ │        │ │  │  │
│                        │         │  └──────────┘ └──────────┘ └───────┘ │  │  │
│                        │         │  ┌──────────┐ ┌──────────┐            │  │  │
│                        │         │  │   RLS    │ │ pgvector │            │  │  │
│                        │         │  │ Policies │ │(Future)  │            │  │  │
│                        │         │  │          │ │          │            │  │  │
│                        │         │  │• Org     │ │• Embeddings          │  │  │
│                        │         │  │• Reports │ │• Semantic Search     │  │  │
│                        │         │  │• Files   │ │• RAG                 │  │  │
│                        │         │  │• Dashboards           │            │  │  │
│                        │         │  │• Settings           │            │  │  │
│                        │         │  └──────────┘ └──────────┘            │  │  │
│                        │         │  ┌──────────┐ ┌──────────┐            │  │  │
│                        │         │  │ Realtime │ │ Edge Fns │            │  │  │
│                        │         │  │ (Future) │ │(Future)  │            │  │  │
│                        │         │  └──────────┘ └──────────┘            │  │  │
│                        │         │                                     │  │  │
│                        │         └─────────────────────────────────────┘  │  │
└────────────────────────┴─────────────────────────────────────────────────┘
```

## Authentication Flow

### 1. User Sign Up

```
User Action                    Frontend                          Backend                    Supabase
─────────────────────────────────────────────────────────────────────────────────────────────────
1. Fill registration form      │
   (email, password, name)     │
                               │── POST /api/auth/register ──────►│
                               │                                  │── signUp() ─────────────────────►│
                               │                                  │                             │── Creates user in GoTrue
                               │                                  │                             │── Returns user + session
                               │                                  │◄──────────────────────────────│
                               │                                  │
                               │                                  │── Create Organization in DB ──►│
                               │                                  │  (org_id, slug, plan=starter)  │
                               │                                  │                                  │
                               │                                  │── Update user metadata ────────►│
                               │                                  │  (org_id, role=owner)          │
                               │                                  │                                  │
                               │◄──── 201 Created + tokens ───────│
                               │                                  │
2. Redirect to /verify-email  │
   (Supabase sends magic link)│
```

### 2. User Login

```
User Action                    Frontend                          Backend                    Supabase
─────────────────────────────────────────────────────────────────────────────────────────────────
1. Fill login form             │
   (email, password)           │
                               │── signInWithPassword() ──────────────────────────────────────►│
                               │                                  │                             │── Validates credentials
                               │                                  │                             │── Creates session
                               │                                  │                             │── Sets auth cookies
                               │◄──── session (access_token,      │
                               │    refresh_token, user) ─────────│
                               │                                  │
                               │                                  │
2. Redirect to /app/chat      │
   (middleware validates)      │
```

### 3. Access Protected Resource

```
User Action                    Frontend                          Backend                    Supabase
─────────────────────────────────────────────────────────────────────────────────────────────────
1. Navigate to /app/*          │
                               │                                 │
2. Middleware runs             │── updateSession() ─────────────────────────────────────────►│
   (verifies session)          │    (refreshes if needed)       │                             │── Returns valid session
                               │◄────────────────────────────────│
                               │                                  │
3. Access allowed              │                                  │
                               │                                  │
4. API call to /chat           │── axios.get('/chat') ───────────►│
   (includes Bearer token)     │    Authorization: Bearer <JWT>   │
                               │                                  │── verify_supabase_jwt() ─────►│
                               │                                  │    (JWKS validation)         │
                               │                                  │                             │── Returns claims
                               │                                  │◄──────────────────────────────│
                               │                                  │
                               │                                  │── Extract: user_id, org_id,  │
                               │                                  │    role, plan, tenant       │
                               │                                  │
                               │                                  │── Load organization context  │
                               │                                  │
                               │◄──── 200 OK + response ──────────│
```

### 4. Token Refresh (Automatic)

```
Supabase handles token refresh automatically via:
- auth-helpers-nextjs middleware
- HttpOnly cookies for session persistence
- Automatic refresh before expiry (5 min threshold)

Frontend doesn't need manual refresh logic!
```

## JWT Validation in Backend

### Supabase JWT Structure

```json
{
  "iss": "https://<project>.supabase.co/auth/v1",
  "sub": "<user-uuid>",
  "aud": "authenticated",
  "role": "authenticated",
  "email": "user@example.com",
  "email_confirmed_at": "2024-01-15T10:30:00Z",
  "phone": "",
  "app_metadata": {
    "provider": "email",
    "providers": ["email"],
    "organization_id": "<org-uuid>",
    "role": "owner",
    "plan": "starter"
  },
  "user_metadata": {
    "full_name": "John Doe"
  },
  "exp": 1705398600,
  "iat": 1705395000
}
```

### Validation Process (`app/auth/supabase.py`)

```python
async def verify_supabase_jwt(token: str) -> dict:
    """
    Validates Supabase JWT using JWKS (RS256).
    
    Local dev: Uses HS256 with supabase_jwt_secret
    Production: Fetches JWKS from Supabase
    """
    # 1. Fetch JWKS from {supabase_url}/auth/v1/keys
    # 2. Extract kid from token header
    # 3. Find matching public key
    # 4. Verify signature
    # 5. Validate exp, aud, iss claims
    # 6. Return claims dict
```

### Principal Extraction (`app/auth/dependencies.py`)

```python
async def get_current_principal(authorization: str) -> Principal:
    # 1. Extract Bearer token
    # 2. Verify with verify_supabase_jwt()
    # 3. Extract claims:
    #    - sub → user_id (UUID)
    #    - email → email
    #    - app_metadata.organization_id → organization_id (UUID)
    #    - app_metadata.role → role
    #    - app_metadata.plan → plan
    # 4. Return Principal for request context
```

## Organization Creation on Signup

When a user registers, the backend automatically creates:

1. **Organization** - Default tenant with starter plan
2. **Workspace** - User's personal workspace within org
3. **Default Settings** - Platform configuration
4. **Default Capabilities** - Based on starter plan
5. **Default License** - Trial license
6. **Default Dashboard** - Empty dashboard
7. **Storage Bucket** - Private bucket for org files

```python
# In auth router register endpoint
org_id = uuid4()
user_id = uuid4()

org = Organization(
    id=org_id,
    name=f"{full_name}'s Organization",
    slug=f"org-{org_id.hex[:8]}",
    plan="starter",
)
session.add(org)

user = User(
    id=user_id,
    organization_id=org_id,
    email=email,
    full_name=full_name,
    hashed_password=hash_password(password),  # Legacy compat
    role="owner",
)
session.add(user)

await session.commit()

# Update Supabase user metadata
await auth_service.create_organization_user(
    supabase_user_id, org_id, "owner"
)
```

## Supabase Storage Integration

### File Upload Flow

```
┌─────────────┐     ┌─────────────┐     ┌─────────────┐     ┌─────────────────┐
│   Frontend  │────►│  /files API │────►│   Storage   │────►│  Supabase       │
│  (upload)   │     │  (FastAPI)  │     │  Service    │     │  Storage Bucket │
└─────────────┘     └─────────────┘     └─────────────┘     └─────────────────┘
                           │                    │
                           ▼                    ▼
                    ┌─────────────┐     ┌─────────────────┐
                    │  Database   │     │  lumina-files   │
                    │  (metadata) │     │  Bucket         │
                    │  File row   │     │  org_id/        │
                    └─────────────┘     │  user_id/       │
                                        │  uuid_filename  │
                                        └─────────────────┘
```

### Storage Path Structure

```
lumina-files/
└── {organization_id}/
    └── {user_id}/
        └── {uuid}_{sanitized_filename}
```

### Allowed File Types

- **CSV**: `text/csv`, `application/csv`
- **Excel**: `application/vnd.ms-excel`, `application/vnd.openxmlformats-officedocument.spreadsheetml.sheet`
- **PDF**: `application/pdf`
- **Images**: `image/png`, `image/jpeg`, `image/gif`, `image/webp`
- **JSON**: `application/json`
- **Text**: `text/plain`

**Max File Size**: 100 MB

### File API Endpoints (Unchanged)

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/files` | List files with pagination |
| POST | `/files` | Upload file to Supabase Storage |
| GET | `/files/{file_id}` | Get file metadata |
| GET | `/files/{file_id}/download` | Download file (streaming) |
| DELETE | `/files/{file_id}` | Delete from Storage and DB |

## Row Level Security (RLS) Policies

### Policy Design

All multi-tenant tables have `organization_id` column. RLS policies ensure:

```sql
-- Enable RLS on all tables
ALTER TABLE organizations ENABLE ROW LEVEL SECURITY;
ALTER TABLE users ENABLE ROW LEVEL SECURITY;
ALTER TABLE files ENABLE ROW LEVEL SECURITY;
ALTER TABLE reports ENABLE ROW LEVEL SECURITY;
ALTER TABLE chat_sessions ENABLE ROW LEVEL SECURITY;
ALTER TABLE chat_messages ENABLE ROW LEVEL SECURITY;
-- ... etc

-- Organization isolation policy (template)
CREATE POLICY org_isolation ON {table}
    USING (organization_id = current_setting('app.current_org_id')::uuid);
```

### Setting Organization Context

```python
# In middleware or dependency
async def set_org_context(principal: Principal):
    await session.execute(
        text("SET LOCAL app.current_org_id = :org_id"),
        {"org_id": str(principal.organization_id)}
    )
```

### Future RLS Tables

| Table | Policy Type |
|-------|-------------|
| organizations | Owner/Admin only |
| users | Org members only |
| files | Org members only |
| reports | Org members only |
| dashboards | Org members only |
| settings | Owner/Admin only |
| licenses | Owner/Admin only |
| chat_sessions | Org members only |
| chat_messages | Session participants only |
| memory_entries | Org members only (future) |
| embeddings | Org members only (future) |

## pgvector Preparation (Future)

### Schema Migration (Not Applied Yet)

```sql
-- Enable pgvector extension
CREATE EXTENSION IF NOT EXISTS vector;

-- Embeddings table for RAG
CREATE TABLE embeddings (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID NOT NULL REFERENCES organizations(id),
    content_hash VARCHAR(64) NOT NULL,
    content_text TEXT NOT NULL,
    embedding vector(1536),  -- OpenAI ada-002 dimension
    metadata JSONB DEFAULT '{}',
    created_at TIMESTAMPTZ DEFAULT now(),
    updated_at TIMESTAMPTZ DEFAULT now()
);

-- Index for similarity search
CREATE INDEX ON embeddings 
    USING ivfflat (embedding vector_cosine_ops)
    WITH (lists = 100);

-- RLS
ALTER TABLE embeddings ENABLE ROW LEVEL SECURITY;
CREATE POLICY org_isolation ON embeddings
    USING (organization_id = current_setting('app.current_org_id')::uuid);
```

### Integration Points (Future)

1. **Document Ingestion**: When files uploaded → chunk → embed → store
2. **Semantic Search**: SQL Engine → vector similarity search
3. **RAG Pipeline**: Supervisor → retrieve relevant chunks → generate response
4. **Knowledge Base**: Enterprise search across all org documents

## Realtime Preparation (Future)

### Channels Structure

```
organization:{org_id}
  ├── dashboard:updates
  ├── agent:status
  ├── reports:generated
  ├── notifications
  └── files:uploaded
```

### Frontend Subscription

```typescript
// Future: Real-time dashboard updates
const channel = supabase.channel(`organization:${orgId}`)
  .on('postgres_changes', { 
    event: '*', 
    schema: 'public', 
    table: 'reports',
    filter: `organization_id=eq.${orgId}`
  }, handleReportChange)
  .subscribe()
```

## Edge Functions Preparation (Future)

### Folder Structure

```
supabase/
├── functions/
│   ├── _shared/
│   │   ├── cors.ts
│   │   └── supabase.ts
│   ├── generate-report/
│   │   └── index.ts
│   ├── process-webhook/
│   │   └── index.ts
│   └── scheduled-tasks/
│       └── index.ts
├── config.toml
└── migrations/
```

### Deployment

```bash
# Deploy functions
supabase functions deploy generate-report

# Set secrets
supabase secrets set OPENAI_API_KEY=xxx
```

## Database Connection

### Configuration

The backend uses SQLAlchemy with asyncpg driver connecting directly to Supabase PostgreSQL:

```python
# app/database/clients.py
async def get_pg_engine() -> AsyncEngine:
    settings = get_settings()
    # Convert sync URL to async
    async_url = settings.database_url.replace(
        "postgresql+psycopg2://", "postgresql+asyncpg://"
    )
    engine = create_async_engine(
        async_url,
        echo=settings.app_debug,
        pool_pre_ping=True,
        pool_size=10,
        max_overflow=20,
    )
    return engine
```

### Connection String Format

```
postgresql://postgres:<password>@db.<project>.supabase.co:5432/postgres
```

### Pool Settings

- **Pool Size**: 10 connections
- **Max Overflow**: 20 connections
- **Pre-ping**: Enabled (handles connection drops)
- **Echo**: Debug mode only

## Migration Notes

### What Changed

| Component | Before | After |
|-----------|--------|-------|
| Auth | Custom JWT (HS256) | Supabase Auth (RS256/JWKS) |
| Password Hash | bcrypt (local) | bcrypt (Supabase managed) |
| Session | Custom refresh tokens | Supabase session cookies |
| Token Refresh | Manual axios interceptor | Automatic (auth-helpers) |
| User Metadata | Local DB only | Supabase app_metadata + local DB |
| File Storage | Local filesystem | Supabase Storage buckets |
| Org Creation | Manual/API | Automatic on signup |

### Backward Compatibility

✅ All existing API endpoints unchanged:
- `/chat`, `/files`, `/dashboard`, `/platform`, `/reports`, `/organizations`

✅ Existing database models preserved:
- No schema migrations required
- Alembic history intact
- Repositories and services unchanged

✅ Frontend API contracts maintained:
- Same request/response formats
- Error envelope format preserved
- Pagination format preserved

### Breaking Changes (Intentional)

1. **JWT Format**: Now Supabase RS256 instead of HS256
2. **Token Source**: Frontend gets tokens from Supabase, not `/auth/login` proxy
3. **Session Storage**: HttpOnly cookies managed by Supabase middleware
4. **Password Reset**: Uses Supabase email flow, not custom endpoints

## Environment Variables

### Backend (.env)

```bash
# Supabase
SUPABASE_URL=https://xxx.supabase.co
SUPABASE_KEY=anon-key
SUPABASE_SERVICE_ROLE_KEY=service-role-key
SUPABASE_JWT_SECRET=your-jwt-secret-for-local-dev

# Database (Supabase PostgreSQL)
POSTGRES_HOST=db.xxx.supabase.co
POSTGRES_PORT=5432
POSTGRES_USER=postgres
POSTGRES_PASSWORD=your-db-password
POSTGRES_DB=postgres
DATABASE_URL=postgresql+psycopg2://postgres:password@db.xxx.supabase.co:5432/postgres

# App
SECRET_KEY=your-secret-key-min-32-chars
JWT_ALGORITHM=HS256  # Legacy only, not used for new tokens
```

### Frontend (.env.local)

```bash
# Supabase
NEXT_PUBLIC_SUPABASE_URL=https://xxx.supabase.co
NEXT_PUBLIC_SUPABASE_ANON_KEY=anon-key

# API
NEXT_PUBLIC_API_URL=http://localhost:8000
NEXT_PUBLIC_APP_URL=http://localhost:3000
```

## Testing Checklist

### Authentication
- [ ] Sign up creates user in Supabase Auth
- [ ] Sign up creates organization in local DB
- [ ] Sign up sets org_id in Supabase app_metadata
- [ ] Login returns valid Supabase session
- [ ] Middleware protects `/app/*` routes
- [ ] Token refresh works automatically
- [ ] Logout clears session
- [ ] Password reset email sends
- [ ] Password reset updates password
- [ ] Email verification works (magic link)

### Authorization
- [ ] JWT validation extracts correct claims
- [ ] Principal has user_id, org_id, role, plan
- [ ] Organization context loaded for requests
- [ ] RLS policies enforce org isolation
- [ ] Cross-org data access blocked

### Storage
- [ ] File upload to Supabase Storage works
- [ ] File metadata saved to local DB
- [ ] File download streams from Storage
- [ ] File delete removes from both Storage and DB
- [ ] File listing respects org boundaries
- [ ] File type/size validation works

### Database
- [ ] SQLAlchemy connects to Supabase PostgreSQL
- [ ] Migrations run correctly
- [ ] Connection pooling works
- [ ] Async queries execute properly

## Deployment Checklist

### Supabase Project Setup

1. Create Supabase project
2. Enable Email auth provider
3. Configure email templates (confirmation, reset)
4. Set Site URL and Redirect URLs
5. Create `lumina-files` storage bucket (private)
6. Enable pgvector extension (for future)
7. Configure RLS policies (run SQL)
8. Set up custom SMTP (optional)

### Backend Deployment

1. Set environment variables
2. Run database migrations
3. Verify Supabase connectivity
4. Test auth endpoints
5. Configure CORS for frontend domain

### Frontend Deployment

1. Set environment variables
2. Build with `next build`
3. Deploy to Vercel/Netlify
4. Configure middleware
5. Test auth flows end-to-end

## Security Considerations

### JWT Security

- **Algorithm**: RS256 (asymmetric) - Supabase managed keys
- **Key Rotation**: Automatic via JWKS endpoint
- **Expiration**: Short-lived access tokens (1 hour)
- **Refresh**: Long-lived refresh tokens (7 days, rotating)
- **Audience**: Validated as `authenticated`
- **Issuer**: Validated as Supabase project URL

### Organization Isolation

- **Database**: RLS policies on all multi-tenant tables
- **Storage**: Path-based isolation (`org_id/user_id/`)
- **API**: Principal-based authorization checks
- **Middleware**: Organization context propagation

### Data Protection

- **At Rest**: Supabase manages encryption
- **In Transit**: TLS 1.2+ enforced
- **Secrets**: Service role key only on backend
- **PII**: Email stored in Supabase Auth (GDPR compliant)

## Troubleshooting

### Common Issues

| Issue | Cause | Solution |
|-------|-------|----------|
| 401 Unauthorized | Expired token | Check middleware refresh logic |
| JWKS fetch fails | Network/DNS | Verify SUPABASE_URL accessible |
| RLS blocks query | Missing org context | Ensure `SET LOCAL app.current_org_id` |
| Storage upload fails | Bucket doesn't exist | Run `ensure_bucket_exists()` |
| CORS errors | Wrong origin | Configure Supabase CORS settings |

### Debugging JWT

```python
# Decode without verification for debugging
import jwt
claims = jwt.decode(token, options={"verify_signature": False})
print(claims)
```

### Local Development

1. Start Supabase locally: `supabase start`
2. Update `.env` with local URLs
3. Run migrations: `supabase db reset`
4. Start backend: `uvicorn app.main:app --reload`
5. Start frontend: `npm run dev`

## Future Enhancements

### Phase 2: OAuth Providers
- Google OAuth
- Microsoft OAuth
- GitHub OAuth
- SAML/SSO for Enterprise

### Phase 3: Advanced Features
- pgvector embeddings for RAG
- Realtime dashboard updates
- Edge Functions for webhooks
- Scheduled report generation
- Audit logging

### Phase 4: Enterprise
- Multi-region deployment
- Custom domains
- Advanced RBAC
- Compliance certifications