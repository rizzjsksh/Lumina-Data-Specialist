# Lumina Supabase Integration - Audit & Refactoring Plan

## Executive Summary

**Current State:** The implementation has Supabase integrated but violates several core architectural requirements:
- Frontend directly calls Supabase Auth (bypassing FastAPI)
- No feature flag for gradual migration
- Missing enterprise tables
- No HttpOnly cookie-based session management
- Next.js API routes proxy to Supabase instead of FastAPI

**Required Architecture:**
```
Next.js Frontend → FastAPI Backend → Supabase (Auth, PostgreSQL, Storage only)
```

---

## 1. Current Implementation Audit

### 1.1 Violations of Requirements

| Requirement | Current State | Violation |
|-------------|---------------|-----------|
| Frontend never calls Supabase for business logic | `useAuth` hook calls `supabase.auth.signInWithPassword()`, `signUp()`, `signOut()`, `resetPasswordForEmail()`, `updateUser()` directly | ❌ **CRITICAL** |
| FastAPI central backend | Next.js `/api/auth/*` routes call Supabase directly | ❌ **CRITICAL** |
| Supabase ONLY for Auth, PostgreSQL, Storage | Frontend uses Supabase client for auth operations | ❌ |
| Feature flag for dual auth | No `USE_SUPABASE_AUTH` flag exists | ❌ |
| HttpOnly cookies for sessions | Uses Bearer tokens in Authorization header | ❌ |
| Enterprise tables | Missing: audit_log, api_keys, usage_metrics, billing_events, ai_provider_config | ❌ |
| No pgvector/Edge/Realtime/NVIDIA | Not implemented (correct) | ✅ |
| Preserve all FastAPI endpoints | Endpoints exist but auth flow bypasses them | ⚠️ PARTIAL |

### 1.2 Files Requiring Changes

#### Backend Files to Modify
```
app/core/config.py                    # Add feature flag, update Supabase URLs
app/auth/supabase.py                  # Refactor for dual auth, HttpOnly cookies
app/auth/dependencies.py              # Support both legacy JWT and Supabase JWT
app/auth/tokens.py                    # Keep for legacy compatibility
app/api/routers/auth.py               # Proxy to Supabase, handle cookies
app/models/models.py                  # Add enterprise tables
app/services/storage.py               # Ensure service role key only on backend
```

#### Frontend Files to Modify
```
lib/supabase/client.ts                # Remove - no direct Supabase client
lib/supabase/server.ts                # Remove - no server Supabase client
lib/supabase/middleware.ts            # Remove - middleware uses Supabase directly
lib/supabase/hooks.ts                 # REFACTOR - use FastAPI endpoints only
middleware.ts                         # REFACTOR - use FastAPI for session check
lib/api/client.ts                     # Update - use HttpOnly cookies
app/api/auth/route.ts                 # REFACTOR - proxy to FastAPI
app/login/page.tsx                    # Update - use FastAPI auth
app/register/page.tsx                 # Update - use FastAPI auth
app/forgot-password/page.tsx          # Update
app/reset-password/page.tsx           # Update
app/verify-email/page.tsx             # Update
components/providers/AuthProvider.tsx # REFACTOR - use FastAPI auth state
```

#### New Files to Create
```
app/models/enterprise.py              # Enterprise tables (audit, API keys, etc.)
app/api/routers/enterprise.py         # Enterprise endpoints
alembic/versions/xxx_enterprise_tables.py  # Migration
```

---

## 2. Refactoring Plan

### 2.1 Phase 1: Backend - Dual Auth System

#### 2.1.1 Configuration Changes (`app/core/config.py`)
```python
# Add feature flag
use_supabase_auth: bool = Field(default=False, alias="USE_SUPABASE_AUTH")

# Update Supabase URL format (remove /rest/v1/)
supabase_url: str = "https://ylmpolxfdogchydwmast.supabase.co"
```

#### 2.1.2 Auth Dependencies (`app/auth/dependencies.py`)
- Create `get_current_principal_unified()` that:
  - If `USE_SUPABASE_AUTH=true`: validates Supabase JWT (RS256/JWKS)
  - If `USE_SUPABASE_AUTH=false`: validates legacy HS256 JWT
  - Both paths return identical `Principal` object
- Add cookie-based token extraction for HttpOnly cookies

#### 2.1.3 Supabase Auth Service (`app/auth/supabase.py`)
- Remove `sign_up`, `sign_in`, `refresh_session` from service (move to router)
- Keep only: `verify_supabase_jwt()`, `get_user()`, `create_organization_user()`
- Add `set_auth_cookies()` / `clear_auth_cookies()` for HttpOnly cookie management

#### 2.1.4 Auth Router (`app/api/routers/auth.py`)
- All endpoints proxy to Supabase but **set HttpOnly cookies**
- `POST /login` → Supabase sign_in → set cookies → return tokens in body (for compatibility)
- `POST /register` → Supabase sign_up → create org in DB → set cookies
- `POST /refresh` → Supabase refresh → rotate cookies
- `POST /logout` → Supabase sign_out → clear cookies
- `POST /forgot-password` → Supabase reset_password_for_email
- `POST /reset-password` → Supabase update_user (password)

### 2.2 Phase 2: Backend - Enterprise Tables

#### 2.2.1 New Models (`app/models/enterprise.py`)
```python
# audit_logs - immutable audit trail
# api_keys - hashed API keys for programmatic access
# usage_metrics - aggregated usage for billing/quotas
# billing_events - subscription changes, payments, invoices
# ai_provider_configs - org-level AI provider credentials
```

#### 2.2.2 Migration Strategy
- Create Alembic migration for new tables
- Add indexes for common query patterns
- RLS policies for multi-tenancy

### 2.3 Phase 3: Frontend - Remove Direct Supabase Calls

#### 2.3.1 Auth Hook (`lib/supabase/hooks.ts` → `lib/auth/hooks.ts`)
```typescript
// BEFORE: Direct Supabase calls
const { data, error } = await supabase.auth.signInWithPassword({ email, password })

// AFTER: FastAPI endpoints
const response = await apiPost('/auth/login', { email, password })
// Cookies automatically set by FastAPI
```

#### 2.3.2 API Client (`lib/api/client.ts`)
- Remove `getAccessToken()` that calls Supabase
- Use `withCredentials: true` for HttpOnly cookies
- Remove token storage from localStorage

#### 2.3.3 Middleware (`middleware.ts`)
- Remove Supabase middleware
- Check for session via FastAPI `/auth/me` endpoint
- Or use cookie presence as heuristic

#### 2.3.4 Auth Pages
- All forms submit to FastAPI endpoints
- No Supabase client imports

#### 2.3.5 AuthProvider
- Fetch user from `/auth/me` on mount
- Use FastAPI endpoints for all auth operations

### 2.4 Phase 4: Storage Service
- Ensure `StorageService` only uses service role key (backend only)
- Frontend gets signed URLs from FastAPI `/files/{id}/url` endpoint

---

## 3. Detailed File Changes

### 3.1 Backend Changes

#### `app/core/config.py`
```python
# ADD:
use_supabase_auth: bool = Field(default=False, validation_alias="USE_SUPABASE_AUTH")
supabase_jwks_url: str = ""  # Computed from supabase_url

# FIX: Remove /rest/v1/ from URL
supabase_url: str = "https://ylmpolxfdogchydwmast.supabase.co"
```

#### `app/auth/tokens.py` - KEEP (legacy compatibility)
- `create_access_token()`, `create_refresh_token()`, `decode_token()`
- Used when `USE_SUPABASE_AUTH=false`

#### `app/auth/supabase.py` - REFACTOR
```python
# REMOVE: SupabaseAuthService.sign_up, sign_in, refresh_session
# KEEP: verify_supabase_jwt(), get_user(), create_organization_user()
# ADD: set_auth_cookies(response, access_token, refresh_token)
# ADD: clear_auth_cookies(response)
```

#### `app/auth/dependencies.py` - REFACTOR
```python
async def get_current_principal(
    authorization: str | None = Header(None),
    access_token_cookie: str | None = Cookie(None),  # NEW
) -> Principal:
    # Try cookie first, then header
    token = access_token_cookie or extract_bearer(authorization)
    
    if settings.use_supabase_auth:
        claims = await verify_supabase_jwt(token)
        return principal_from_supabase_claims(claims)
    else:
        claims = decode_token(token)  # legacy
        return principal_from_legacy_claims(claims)
```

#### `app/api/routers/auth.py` - REFACTOR
```python
@router.post("/login")
async def login(payload: LoginRequest, response: Response):
    auth_service = get_supabase_auth_service()
    result = await auth_service.sign_in(payload.email, payload.password)
    
    # Set HttpOnly cookies
    set_auth_cookies(response, result["access_token"], result["refresh_token"])
    
    return Envelope(data=TokenResponse(...))

@router.post("/logout")
async def logout(response: Response):
    clear_auth_cookies(response)
    return Response(status_code=204)
```

#### `app/models/enterprise.py` - NEW
```python
class AuditLog(Base):
    id, organization_id, user_id, action, resource_type, resource_id
    old_values, new_values, ip_address, user_agent, created_at

class APIKey(Base):
    id, organization_id, name, key_hash (bcrypt), key_prefix
    permissions, last_used_at, expires_at, created_at, revoked_at

class UsageMetric(Base):
    id, organization_id, metric_name, value, period_start, period_end

class BillingEvent(Base):
    id, organization_id, event_type, amount_cents, currency
    stripe_event_id, metadata, created_at

class AIProviderConfig(Base):
    id, organization_id, provider, encrypted_credentials
    is_default, created_at, updated_at
```

### 3.2 Frontend Changes

#### `lib/api/client.ts` - REFACTOR
```typescript
const createApiClient = () => {
  const client = axios.create({
    baseURL: API_BASE_URL,
    withCredentials: true,  // Enable HttpOnly cookies
    // REMOVE: token interceptors, localStorage token storage
  })
  // KEEP: request/response interceptors for errors
  return client
}
```

#### `lib/auth/hooks.ts` - NEW (replaces `lib/supabase/hooks.ts`)
```typescript
export function useAuth() {
  const signIn = async (email: string, password: string) => {
    await apiPost('/auth/login', { email, password })
    // Cookies set automatically
    router.refresh()
  }
  // All methods call FastAPI endpoints
}
```

#### `middleware.ts` - REFACTOR
```typescript
export async function middleware(request: NextRequest) {
  // Check for session cookie or call FastAPI /auth/me
  const hasSession = request.cookies.get('access_token')
  
  if (isProtectedRoute && !hasSession) {
    return NextResponse.redirect(new URL('/login', request.url))
  }
  return NextResponse.next()
}
```

#### Delete Files
- `lib/supabase/client.ts`
- `lib/supabase/server.ts`
- `lib/supabase/middleware.ts`
- `lib/supabase/hooks.ts`
- `app/api/auth/route.ts` (or refactor to proxy)

---

## 4. Security Review

### 4.1 Current Issues
| Issue | Severity | Fix |
|-------|----------|-----|
| Service role key in frontend build | N/A (not in frontend) | ✅ OK |
| Bearer tokens in localStorage | HIGH | Use HttpOnly cookies |
| No CSRF protection | MEDIUM | SameSite=Lax cookies + CSRF token for mutations |
| Supabase anon key exposed | LOW | Expected for client-side auth |
| No rate limiting on auth endpoints | MEDIUM | Add slowapi/rate-limiter |

### 4.2 Cookie Configuration
```python
# HttpOnly, Secure, SameSite=Lax
response.set_cookie(
    "access_token",
    value=access_token,
    httponly=True,
    secure=settings.app_env == "production",
    samesite="lax",
    max_age=settings.access_token_expire_minutes * 60,
    path="/",
)
response.set_cookie(
    "refresh_token",
    value=refresh_token,
    httponly=True,
    secure=settings.app_env == "production",
    samesite="lax",
    max_age=settings.refresh_token_expire_days * 86400,
    path="/",
)
```

---

## 5. Migration Steps

### Step 1: Backend Preparation (Week 1)
1. Add `USE_SUPABASE_AUTH` feature flag to config
2. Implement dual auth in `dependencies.py`
3. Refactor `auth/supabase.py` - remove sign_in/sign_up, keep verification
4. Update `auth/router.py` to set HttpOnly cookies
5. Add enterprise models and migration
6. Test both auth modes work

### Step 2: Frontend Refactor (Week 2)
1. Create new `lib/auth/hooks.ts` using FastAPI endpoints
2. Update `lib/api/client.ts` for `withCredentials: true`
3. Refactor `middleware.ts` to not use Supabase
4. Update all auth pages to use new hooks
5. Remove `lib/supabase/` directory
6. Update `AuthProvider` to use FastAPI `/auth/me`

### Step 3: Integration Testing (Week 3)
1. Test login/register/forgot/reset flows end-to-end
2. Verify cookies set correctly
3. Test token refresh on expiry
4. Test logout clears cookies
5. Verify all existing FastAPI endpoints work
6. Test with `USE_SUPABASE_AUTH=false` (legacy)

### Step 4: Production Migration (Week 4)
1. Deploy with `USE_SUPABASE_AUTH=true`
2. Monitor auth metrics
3. After verification, remove legacy auth code
4. Remove `secret_key`, `jwt_algorithm` from config

---

## 6. Breaking Changes

| Change | Impact | Mitigation |
|--------|--------|------------|
| Auth now uses HttpOnly cookies | Frontend can't read tokens from localStorage | Use `withCredentials: true` |
| No direct Supabase client in frontend | Components using `supabase` from hooks break | Migrate to FastAPI endpoints |
| `/api/auth/*` Next.js routes removed | Any direct calls to these break | Proxy to FastAPI |
| Legacy JWT validation removed (eventually) | Old tokens invalid | Feature flag for transition |

---

## 7. Test Checklist

### Authentication Flows
- [ ] Email/password login → sets HttpOnly cookies → redirects to app
- [ ] Registration → creates org in DB → sets cookies → redirects
- [ ] Access token expiry → auto-refresh via cookie → request succeeds
- [ ] Refresh token expiry → redirect to login
- [ ] Logout → clears cookies → redirects to login
- [ ] Forgot password → email sent via Supabase
- [ ] Reset password → updates in Supabase → redirects to login
- [ ] Email verification → magic link works

### Authorization
- [ ] Protected routes redirect unauthenticated users
- [ ] Authenticated users can access `/app/*`
- [ ] Principal has correct `user_id`, `organization_id`, `role`, `plan`
- [ ] RLS policies enforce org isolation

### API Compatibility
- [ ] All existing FastAPI endpoints return 200
- [ ] `/chat`, `/files`, `/dashboard`, `/reports` work
- [ ] WebSocket connections (if any) work with cookies
- [ ] File upload/download works with signed URLs

### Enterprise Features
- [ ] Audit logs created for auth events
- [ ] API key creation/validation works
- [ ] Usage metrics recorded
- [ ] Billing events recorded

### Dual Auth Mode
- [ ] `USE_SUPABASE_AUTH=false` uses legacy JWT
- [ ] `USE_SUPABASE_AUTH=true` uses Supabase JWT
- [ ] Both produce identical `Principal` object

---

## 8. Environment Variables

### Backend (`.env`)
```bash
# Feature flag
USE_SUPABASE_AUTH=true

# Supabase
SUPABASE_URL=https://ylmpolxfdogchydwmast.supabase.co
SUPABASE_KEY=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9... (anon)
SUPABASE_SERVICE_ROLE_KEY=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9... (service)

# Database (Supabase PostgreSQL)
DATABASE_URL=postgresql+psycopg2://postgres:h0BHVjAsOZnlBhYj@db.ylmpolxfdogchydwmast.supabase.co:5432/postgres

# Legacy (keep for dual auth)
SECRET_KEY=your-32-char-secret-key
JWT_ALGORITHM=HS256
```

### Frontend (`.env.local`)
```bash
NEXT_PUBLIC_API_URL=http://localhost:8000
NEXT_PUBLIC_APP_URL=http://localhost:3000
# REMOVE: NEXT_PUBLIC_SUPABASE_URL, NEXT_PUBLIC_SUPABASE_ANON_KEY
```

---

## 9. Architecture Diagram (Post-Refactor)

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                            LUMINA PLATFORM                                     │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  ┌──────────────────┐      HttpOnly Cookies      ┌──────────────────────┐   │
│  │   FRONTEND       │ ◄─────────────────────────► │    BACKEND           │   │
│  │   (Next.js)      │      Bearer Token (API)     │    (FastAPI)         │   │
│  │                  │                             │                      │   │
│  │  • Auth Hooks    │                             │  • Auth Router       │   │
│  │  • API Client    │                             │  • Principal Dep     │   │
│  │  • Middleware    │                             │  • Dual Auth         │   │
│  │  • AuthProvider  │                             │  • HttpOnly Cookies  │   │
│  │  • NO Supabase   │                             │  • NO Business Logic │   │
│  └──────────────────┘                             └──────────┬───────────┘   │
│                                                             │               │
│                    ┌────────────────────────────────────────┼───────────┐   │
│                    │           SUPABASE INFRASTRUCTURE       │           │   │
│                    │                                         │           │   │
│                    │  ┌──────────┐  ┌──────────┐  ┌────────┐ │           │   │
│                    │  │   Auth   │  │PostgreSQL│  │Storage │ │           │   │
│                    │  │ (GoTrue) │  │ (Direct) │  │Buckets │ │           │   │
│                    │  │          │  │          │  │        │ │           │   │
│                    │  │ • Signup │  │ • Models │  │• Files │ │           │   │
│                    │  │ • Login  │  │ • Repos  │  │• Signed│ │           │   │
│                    │  │ • Refresh│  │ • Services│ │ URLs   │ │           │   │
│                    │  │ • OAuth  │  │ • Migrations        │           │   │
│                    │  └──────────┘  └──────────┘  └────────┘ │           │   │
│                    │                                         │           │   │
│                    │  ❌ NO: pgvector, Realtime, Edge Fns    │           │   │
│                    │  ❌ NO: Business Logic                  │           │   │
│                    └─────────────────────────────────────────┘           │   │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 10. Sign-Off Checklist

- [ ] Architecture review complete
- [ ] Security review complete
- [ ] Backend refactor implemented and tested
- [ ] Frontend refactor implemented and tested
- [ ] Enterprise tables migrated
- [ ] Dual auth mode verified
- [ ] Load testing passed
- [ ] Documentation updated
- [ ] Team trained on new flow
- [ ] Production deployment plan approved

---

*Document Version: 1.0*
*Date: 2025*
*Status: Awaiting Approval for Implementation*