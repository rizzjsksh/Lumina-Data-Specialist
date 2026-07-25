# Lumina Frontend Architecture

## System Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                        Lumina Frontend                          │
├─────────────────────────────────────────────────────────────────┤
│  Next.js 15 App Router                                          │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐          │
│  │   Providers  │  │   Middleware │  │   Layout     │          │
│  │  - Query     │  │  - Auth      │  │  - Root      │          │
│  │  - Theme     │  │  - Session   │  │  - Dashboard │          │
│  │  - Auth      │  │  - Org       │  │  - Auth      │          │
│  │  - Session   │  └──────────────┘  │  - Settings  │          │
│  │  - Org       │                     └──────────────┘          │
│  └──────────────┘                                              │
├─────────────────────────────────────────────────────────────────┤
│  Components Layer                                               │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐           │
│  │    UI    │ │  Layout  │ │ Feedback │ │  Forms   │           │
│  │ (Radix)  │ │ (Sidebar,│ │(Toast,   │ │(RHF+Zod) │           │
│  │          │ │  Header) │ │ Modal)   │ │          │           │
│  └──────────┘ └──────────┘ └──────────┘ └──────────┘           │
├─────────────────────────────────────────────────────────────────┤
│  Features Layer (Domain-Driven)                                 │
│  ┌────────┐ ┌────────┐ ┌────────┐ ┌────────┐ ┌────────┐        │
│  │  Chat  │ │   SQL  │ │ Python │ │Dashboard│ │ Reports│        │
│  └────────┘ └────────┘ └────────┘ └────────┘ └────────┘        │
├─────────────────────────────────────────────────────────────────┤
│  Core Libraries                                                 │
│  ┌──────────────┐ ┌──────────────┐ ┌──────────────┐            │
│  │  API Client  │ │  Supabase    │ │  React Query │            │
│  │   (Axios)    │ │   Client     │ │   (TanStack) │            │
│  └──────────────┘ └──────────────┘ └──────────────┘            │
├─────────────────────────────────────────────────────────────────┤
│  Infrastructure                                                 │
│  ┌──────────────┐ ┌──────────────┐ ┌──────────────┐            │
│  │   Config     │ │   Types      │ │   Utils      │            │
│  │   (Env)      │ │   (API/Auth) │ │   (Helpers)  │            │
│  └──────────────┘ └──────────────┘ └──────────────┘            │
└─────────────────────────────────────────────────────────────────┘
```

## Design Principles

### 1. Separation of Concerns

- **Providers**: Cross-cutting concerns (theme, auth, query)
- **Components**: Reusable UI building blocks
- **Features**: Business logic grouped by domain
- **Hooks**: Shared logic extraction
- **Services**: External integrations

### 2. Type Safety First

- Strict TypeScript configuration
- Zod schemas for runtime validation
- API types generated from OpenAPI (future)
- No `any` types in production code

### 3. Server-First Rendering

- Default to Server Components
- Client Components only when needed
- Streaming with Suspense
- Edge-ready middleware

### 4. Progressive Enhancement

- Works without JavaScript (core flows)
- Enhanced with client-side interactivity
- Graceful degradation

## Data Flow

```
User Action
     │
     ▼
┌─────────────┐
│  Component  │
└──────┬──────┘
       │
       ▼
┌─────────────┐     ┌─────────────┐
│    Hook     │────▶│  React Query│
└─────────────┘     └──────┬──────┘
                           │
                           ▼
                    ┌─────────────┐
                    │  API Client │
                    │   (Axios)   │
                    └──────┬──────┘
                           │
              ┌────────────┼────────────┐
              ▼            ▼            ▼
        ┌─────────┐ ┌──────────┐ ┌──────────┐
        │ Backend │ │ Supabase │ │  File    │
        │  API    │ │  Auth    │ │  Storage │
        └─────────┘ └──────────┘ └──────────┘
```

## Authentication Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    Auth Flow                                 │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  1. Middleware checks session on every request              │
│     │                                                        │
│     ▼                                                        │
│  ┌─────────────┐    2. No session? Redirect to /auth/login  │
│  │ Middleware  │──────────────────────────────────────────▶  │
│  │ (Edge)      │                                             │
│  └──────┬──────┘                                             │
│         │                                                    │
│         ▼ 3. Valid session? Continue                         │
│  ┌─────────────┐                                             │
│  │  Providers  │                                             │
│  │             │  4. AuthProvider initializes                │
│  │ - Auth      │     - getSession()                          │
│  │ - Session   │     - onAuthStateChange listener            │
│  │ - Org       │                                             │
│  └─────────────┘                                             │
│         │                                                    │
│         ▼                                                    │
│  ┌─────────────┐                                             │
│  │  Components │  5. useAuth() provides user/session        │
│  │             │     - signIn, signUp, signOut              │
│  │ - useAuth   │     - OAuth providers                       │
│  └─────────────┘                                             │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

## Organization Context

```
┌─────────────────────────────────────────────────────────────┐
│                  Organization Context                        │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  OrganizationProvider                                       │
│  │                                                          │
│  ├── currentOrganization (from localStorage)                │
│  ├── organizations[] (user's orgs)                          │
│  ├── membership (user's role in current org)                │
│  ├── switchOrganization(orgId)                              │
│  ├── createOrganization(data)                               │
│  ├── inviteMember(email, role)                              │
│  └── removeMember(userId)                                   │
│                                                              │
│  Consumed via: useOrganization()                            │
│                                                              │
│  Features access current org via:                           │
│  - queryKeys.chat.conversations(orgId)                      │
│  - queryKeys.sql.workspaces(orgId)                          │
│  - etc.                                                     │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

## API Layer

### Request Flow

```
Component
    │
    ▼
Hook (useQuery/useMutation)
    │
    ▼
API Client (Axios Instance)
    │
    ├── Request Interceptor
    │   ├── Add X-Request-ID
    │   ├── Add Authorization header
    │   └── Log (dev)
    │
    ▼
Network Request
    │
    ▼
Response Interceptor
    │
    ├── Normalize response
    │   ├── Extract data
    │   ├── Handle pagination
    │   └── Transform errors
    │
    ├── Retry logic (408, 429, 5xx)
    │
    ├── 401 handling
    │   ├── Attempt token refresh
    │   └── Redirect to login
    │
    ▼
Return typed response
```

### Error Handling

```typescript
// Normalized error structure
interface ApiError {
  code: string;           // HTTP_404, VALIDATION_ERROR, etc.
  message: string;        // Human readable
  details?: Record<string, unknown>;
  statusCode: number;
  requestId: string;
  timestamp: string;
  path?: string;
  method?: string;
}
```

## State Management Strategy

### React Query (Server State)

| Concern | Solution |
|---------|----------|
| Caching | Automatic, configurable staleTime |
| Deduplication | Same query = single request |
| Background refetch | On window focus, reconnect |
| Optimistic updates | onMutate / onError / onSettled |
| Pagination | useInfiniteQuery |
| Prefetching | queryClient.prefetchQuery |

### Zustand (Client State)

```typescript
// Minimal global state
interface AppState {
  // UI state only
  sidebarOpen: boolean;
  theme: 'light' | 'dark' | 'system';
  
  // Actions
  toggleSidebar: () => void;
  setTheme: (t: Theme) => void;
}
```

### What NOT to Put in Global State

- ❌ Server data (use React Query)
- ❌ Form state (use React Hook Form)
- ❌ Component-local state (use useState)
- ❌ URL state (use Next.js router)

## Routing Architecture

```
app/
├── (auth)/                    # Auth group (no layout)
│   ├── login/
│   ├── signup/
│   ├── callback/
│   └── reset-password/
├── (dashboard)/               # Protected dashboard group
│   ├── layout.tsx            # Sidebar + Header
│   ├── page.tsx              # Overview
│   ├── chat/
│   ├── sql/
│   ├── python/
│   ├── dashboard/
│   ├── reports/
│   ├── files/
│   ├── teams/
│   └── settings/
├── api/                       # API routes (proxy)
│   └── proxy/[...path]/
└── layout.tsx                # Root layout + Providers
```

### Route Protection

```typescript
// middleware.ts
export async function middleware(request: NextRequest) {
  // 1. Refresh session
  // 2. Check auth for protected routes
  // 3. Redirect unauthenticated to login
  // 4. Redirect authenticated away from auth pages
  // 5. Add user headers for downstream
}
```

## Component Architecture

### Base Components (UI)

```typescript
// components/ui/button.tsx
const buttonVariants = cva(baseClasses, {
  variants: {
    variant: { default, destructive, outline, ghost, link },
    size: { default, sm, lg, xl, icon },
  },
});

// Usage
<Button variant="destructive" size="lg" onClick={handleDelete}>
  Delete
</Button>
```

### Compound Components

```typescript
// components/ui/dropdown-menu.tsx
<DropdownMenu>
  <DropdownMenuTrigger>Options</DropdownMenuTrigger>
  <DropdownMenuContent>
    <DropdownMenuItem>Edit</DropdownMenuItem>
    <DropdownMenuSeparator />
    <DropdownMenuItem variant="destructive">Delete</DropdownMenuItem>
  </DropdownMenuContent>
</DropdownMenu>
```

### Feature Components

```typescript
// features/chat/components/ConversationList.tsx
export function ConversationList({ orgId }: { orgId: string }) {
  const { data, isLoading } = useConversations(orgId);
  
  if (isLoading) return <ConversationListSkeleton />;
  
  return (
    <ScrollArea>
      {data?.map(conv => (
        <ConversationItem key={conv.id} conversation={conv} />
      ))}
    </ScrollArea>
  );
}
```

## Styling Architecture

### Design Tokens (CSS Variables)

```css
:root {
  /* Colors */
  --background: 0 0% 100%;
  --foreground: 222.2 84% 4.9%;
  --primary: 221.2 83.2% 53.3%;
  --primary-foreground: 210 40% 98%;
  /* ... */
  
  /* Spacing */
  --space-1: 0.25rem;
  --space-2: 0.5rem;
  /* ... */
  
  /* Typography */
  --font-sans: var(--font-inter);
  --font-mono: var(--font-jetbrains-mono);
  
  /* Shadows */
  --shadow-sm: 0 1px 2px 0 rgb(0 0 0 / 0.05);
  /* ... */
  
  /* Radius */
  --radius-sm: 0.375rem;
  --radius-md: 0.5rem;
  --radius-lg: 0.75rem;
}
```

### Dark Mode

```css
.dark {
  --background: 222.2 84% 4.9%;
  --foreground: 210 40% 98%;
  /* ... */
}
```

### Utility Classes

```css
@layer utilities {
  .text-balance { text-wrap: balance; }
  .animate-in { animation: animate-in 0.2s ease-out; }
  .glass { background: hsl(var(--background) / 0.8); backdrop-filter: blur(12px); }
}
```

## Testing Architecture

### Test Pyramid

```
           E2E Tests (Playwright)
          /                        \
   Integration Tests (React Testing Library)
  /                                    \
Unit Tests (Jest + React Testing Library)
```

### Test Organization

```
src/
├── components/
│   ├── ui/
│   │   ├── button.tsx
│   │   └── button.test.tsx          # Unit
│   └── layout/
│       ├── sidebar.tsx
│       └── sidebar.test.tsx         # Unit
├── features/
│   └── chat/
│       ├── components/
│       │   ├── ConversationList.tsx
│       │   └── ConversationList.test.tsx  # Integration
│       └── hooks/
│           ├── useConversations.ts
│           └── useConversations.test.ts   # Unit
└── e2e/
    ├── auth.spec.ts                 # E2E
    └── chat.spec.ts                 # E2E
```

## Performance Budgets

| Metric | Target |
|--------|--------|
| First Contentful Paint | < 1.5s |
| Largest Contentful Paint | < 2.5s |
| Time to Interactive | < 3.5s |
| Cumulative Layout Shift | < 0.1 |
| First Input Delay | < 100ms |
| Total Bundle Size | < 200KB (gzipped) |
| JavaScript Bundle | < 150KB (gzipped) |

## Security

### Content Security Policy

```javascript
// next.config.js
headers: [
  {
    key: 'Content-Security-Policy',
    value: [
      "default-src 'self'",
      "script-src 'self' 'unsafe-eval' 'unsafe-inline'",
      "style-src 'self' 'unsafe-inline'",
      "img-src 'self' data: https:",
      "font-src 'self' data:",
      "connect-src 'self' https://*.supabase.co wss://*.supabase.co",
      "frame-ancestors 'none'",
    ].join('; '),
  },
]
```

### Security Headers

- X-Frame-Options: DENY
- X-Content-Type-Options: nosniff
- X-XSS-Protection: 1; mode=block
- Referrer-Policy: origin-when-cross-origin
- Permissions-Policy: camera=(), microphone=(), geolocation=()

## Deployment

### Build Process

```bash
# Development
npm run dev

# Production build
npm run build

# Type checking
npm run type-check

# Linting
npm run lint

# Testing
npm run test
npm run test:e2e
```

### Environment Variables

```env
# Required
NEXT_PUBLIC_API_URL=
NEXT_PUBLIC_SUPABASE_URL=
NEXT_PUBLIC_SUPABASE_ANON_KEY=

# Optional
NEXT_PUBLIC_AXIOM_TOKEN=
NEXT_PUBLIC_AXIOM_DATASET=
```

---

*Architecture Version: 0.1.0*
*Last Updated: 2024*