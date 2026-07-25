# Lumina Data Specialist

Enterprise AI Data Analyst Platform - Frontend Foundation

## Overview

This is the production-ready frontend foundation for Lumina, an Enterprise AI Data Analyst Platform. Built with modern technologies and enterprise-grade architecture patterns.

## Tech Stack

- **Framework**: Next.js 15 (App Router)
- **Language**: TypeScript 5.6+
- **Styling**: Tailwind CSS 3.4+ with CSS Variables
- **UI Components**: Radix UI + shadcn/ui patterns
- **State Management**: TanStack React Query 5 + Zustand
- **Forms**: React Hook Form + Zod
- **Authentication**: Supabase Auth
- **API Client**: Axios with interceptors
- **Testing**: Jest + React Testing Library + Playwright
- **Storybook**: Component documentation

## Features

- ✅ Complete design system with dark mode
- ✅ Enterprise API client with retry/error handling
- ✅ Supabase authentication infrastructure
- ✅ React Query configuration with typed hooks
- ✅ Organization context management
- ✅ Protected routes with middleware
- ✅ Toast notifications
- ✅ Skeleton loading states
- ✅ Accessible components (WCAG 2.1 AA)
- ✅ Responsive design
- ✅ Type-safe environment configuration
- ✅ Comprehensive documentation

## Getting Started

### Prerequisites

- Node.js 20+
- npm 10+
- Supabase account (for auth)

### Installation

```bash
# Clone repository
git clone https://github.com/rizzjsksh/Lumina-Data-Specialist.git
cd Lumina-Data-Specialist

# Install dependencies
npm install

# Copy environment variables
cp .env.example .env.local

# Configure environment variables
# Edit .env.local with your Supabase and API credentials

# Start development server
npm run dev
```

### Environment Variables

| Variable | Description | Required |
|----------|-------------|----------|
| `NEXT_PUBLIC_API_URL` | Backend API URL | Yes |
| `NEXT_PUBLIC_SUPABASE_URL` | Supabase project URL | Yes |
| `NEXT_PUBLIC_SUPABASE_ANON_KEY` | Supabase anonymous key | Yes |
| `SUPABASE_SERVICE_ROLE_KEY` | Supabase service role key | Yes |
| `NEXT_PUBLIC_AUTH_REDIRECT_URL` | OAuth redirect URL | Yes |

## Project Structure

```
src/
├── app/                    # Next.js App Router pages
│   ├── (auth)/            # Auth route group
│   ├── (dashboard)/       # Protected dashboard routes
│   ├── api/               # API routes (proxy)
│   ├── globals.css        # Global styles & design tokens
│   ├── layout.tsx         # Root layout
│   ├── page.tsx           # Landing page
│   └── providers.tsx      # Provider composition
├── components/
│   ├── ui/                # Base UI components (shadcn/ui)
│   ├── layout/            # Layout components
│   ├── feedback/          # Toast, Alert, Modal
│   ├── navigation/        # Nav, Breadcrumb, Tabs
│   ├── data-display/      # Table, Card, Chart
│   ├── forms/             # Form components
│   ├── overlays/          # Dialog, Drawer, Popover
│   └── providers/         # Provider components
├── features/              # Feature-based modules
│   ├── chat/
│   ├── sql/
│   ├── python/
│   ├── dashboard/
│   ├── reports/
│   ├── files/
│   ├── teams/
│   └── platform/
├── hooks/                 # Custom React hooks
│   ├── api/              # API-related hooks
│   ├── auth/             # Auth hooks
│   ├── ui/               # UI hooks
│   └── data/             # Data fetching hooks
├── lib/                   # Core libraries
│   ├── api/              # API client & React Query
│   ├── supabase/         # Supabase client & types
│   └── utils/            # Utility functions
├── providers/            # React Context providers
├── services/             # Business logic services
├── types/                # TypeScript types
├── config/               # Configuration
├── constants/            # Application constants
├── utils/                # Utility functions
└── styles/               # Additional styles
```

## Design System

### Colors

All colors use HSL CSS variables for theming:

```css
:root {
  --background: 0 0% 100%;
  --foreground: 222.2 84% 4.9%;
  --primary: 221.2 83.2% 53.3%;
  --primary-foreground: 210 40% 98%;
  /* ... */
}

.dark {
  --background: 222.2 84% 4.9%;
  --foreground: 210 40% 98%;
  --primary: 217.2 91.2% 59.8%;
  /* ... */
}
```

### Typography

Fluid typography using `clamp()`:

```css
--font-size-display-xl: clamp(2.5rem, 5vw, 4rem);
--font-size-body-lg: 1rem;
--font-size-body-md: 0.875rem;
```

### Spacing

4px base unit scale: `0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 14, 16, 18, 20, 24, 28, 32, 36, 40, 44, 48, 52, 56, 60, 64, 72, 80, 96`

## API Client

Enterprise-grade Axios instance with:

- Automatic Authorization headers
- Request/Response interceptors
- Request IDs for tracing
- Error normalization
- Exponential backoff retry
- File upload/download support
- Typed responses

```typescript
import { apiClient } from '@/lib/api/client';

// GET request
const { data } = await apiClient.get<User[]>('/users');

// POST with typed response
const { data } = await apiClient.post<User>('/users', userData);

// File upload
await apiClient.upload('/files', [{ file, fieldName: 'file' }]);

// File download
await apiClient.download('/files/123', { filename: 'report.pdf' });
```

## React Query

Pre-configured with:

- 5-minute stale time
- 30-minute cache time
- Automatic retries
- Optimistic updates
- Query key factory

```typescript
import { useQuery, useMutation } from '@tanstack/react-query';
import { queryKeys } from '@/lib/api/query';
import { apiClient } from '@/lib/api/client';

const { data } = useQuery({
  queryKey: queryKeys.chat.conversations(orgId),
  queryFn: () => apiClient.get<Conversation[]>(`/orgs/${orgId}/conversations`),
});

const mutation = useMutation({
  mutationFn: (data) => apiClient.post('/conversations', data),
  onSuccess: () => queryClient.invalidateQueries({ queryKey: queryKeys.chat.conversations(orgId) }),
});
```

## Authentication

Supabase Auth integration with:

- Email/password authentication
- OAuth providers (GitHub, Google, Azure, GitLab)
- Session management
- Protected routes via middleware
- Organization context

```typescript
import { useAuth } from '@/providers/AuthProvider';

function LoginForm() {
  const { signIn, isLoading } = useAuth();
  
  const handleSubmit = async (email: string, password: string) => {
    const { error } = await signIn(email, password);
    if (error) toast.error(error.message);
  };
}
```

## Organization Context

Multi-tenant organization support:

```typescript
import { useOrganization } from '@/providers/OrganizationProvider';

function WorkspaceSwitcher() {
  const { organizations, currentOrganization, switchOrganization } = useOrganization();
  
  return (
    <Select value={currentOrganization?.id} onValueChange={switchOrganization}>
      {organizations.map(org => (
        <SelectItem key={org.id} value={org.id}>{org.name}</SelectItem>
      ))}
    </Select>
  );
}
```

## Available Scripts

```bash
# Development
npm run dev              # Start dev server with Turbopack
npm run dev:debug        # Start with debugging

# Building
npm run build            # Production build
npm run start            # Start production server

# Code Quality
npm run lint             # Run ESLint
npm run lint:fix         # Fix ESLint errors
npm run type-check       # TypeScript type checking
npm run format           # Format with Prettier
npm run format:check     # Check formatting
npm run lint:all         # Run all checks

# Testing
npm run test             # Run unit tests
npm run test:watch       # Watch mode
npm run test:coverage    # Coverage report
npm run test:e2e         # Playwright E2E tests

# Storybook
npm run storybook        # Start Storybook
npm run build-storybook  # Build static Storybook

# Database (if using Prisma)
npm run db:push          # Push schema changes
npm run db:studio        # Open Prisma Studio
npm run db:generate      # Generate Prisma Client
npm run db:migrate       # Run migrations
```

## Testing Strategy

### Unit Tests (Jest + RTL)

- Component rendering
- User interactions
- Hook behavior
- Utility functions

```typescript
// button.test.tsx
render(<Button onClick={handleClick}>Click</Button>);
fireEvent.click(screen.getByRole('button'));
expect(handleClick).toHaveBeenCalled();
```

### E2E Tests (Playwright)

Critical user journeys:

- Authentication flows
- Organization switching
- Core feature workflows

```typescript
// auth.spec.ts
test('user can login', async ({ page }) => {
  await page.goto('/auth/login');
  await page.fill('[name="email"]', 'test@example.com');
  await page.fill('[name="password"]', 'password');
  await page.click('button[type="submit"]');
  await expect(page).toHaveURL('/dashboard');
});
```

## Deployment

### Vercel (Recommended)

```bash
# Install Vercel CLI
npm i -g vercel

# Deploy
vercel

# Production
vercel --prod
```

### Docker

```dockerfile
# Dockerfile
FROM node:20-alpine AS builder
WORKDIR /app
COPY package*.json ./
RUN npm ci
COPY . .
RUN npm run build

FROM node:20-alpine AS runner
WORKDIR /app
COPY --from=builder /app/public ./public
COPY --from=builder /app/.next/standalone ./
COPY --from=builder /app/.next/static ./.next/static
EXPOSE 3000
CMD ["node", "server.js"]
```

## Architecture Documentation

- [Architecture Overview](ARCHITECTURE.md)
- [Development Guidelines](DEVELOPMENT_GUIDELINES.md)

## Contributing

1. Fork the repository
2. Create feature branch (`git checkout -b feature/amazing-feature`)
3. Commit changes (`git commit -m 'feat: add amazing feature'`)
4. Push to branch (`git push origin feature/amazing-feature`)
5. Open Pull Request

### Commit Convention

Follow [Conventional Commits](https://www.conventionalcommits.org/):

```
feat: add new feature
fix: bug fix
docs: documentation changes
style: formatting changes
refactor: code restructuring
test: test additions
chore: maintenance tasks
```

## License

Proprietary - Lumina Enterprise AI Data Analyst Platform

## Support

For issues and feature requests, please use the internal issue tracker.
