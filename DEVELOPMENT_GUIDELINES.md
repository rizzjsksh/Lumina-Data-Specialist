# Lumina Frontend Development Guidelines

## Table of Contents

1. [Getting Started](#getting-started)
2. [Code Style](#code-style)
3. [Component Development](#component-development)
4. [State Management](#state-management)
5. [API Integration](#api-integration)
6. [Testing](#testing)
7. [Accessibility](#accessibility)
8. [Performance](#performance)
9. [Git Workflow](#git-workflow)
10. [Debugging](#debugging)

## Getting Started

### Prerequisites

- Node.js 20+
- npm 10+
- Git

### Installation

```bash
# Clone repository
git clone <repository-url>
cd lumina-frontend

# Install dependencies
npm install

# Copy environment variables
cp .env.example .env.local

# Start development server
npm run dev
```

### Available Scripts

```bash
npm run dev          # Start dev server with Turbopack
npm run build        # Production build
npm run start        # Start production server
npm run lint         # Run ESLint
npm run lint:fix     # Fix ESLint errors
npm run type-check   # TypeScript type checking
npm run format       # Format with Prettier
npm run format:check # Check formatting
npm run test         # Run unit tests
npm run test:watch   # Watch mode
npm run test:coverage # Coverage report
npm run test:e2e     # Playwright E2E tests
npm run storybook    # Start Storybook
npm run lint:all     # Run all checks
```

## Code Style

### TypeScript

- Use strict mode (enabled in tsconfig)
- Prefer `type` over `interface` for unions/intersections
- Use `interface` for object shapes that could be extended
- Avoid `any` - use `unknown` or proper types
- Enable `noUncheckedIndexedAccess`
- Use type inference when obvious

```typescript
// Good
const user = getUser(); // inferred
const users: User[] = []; // explicit when needed

// Avoid
const user: any = getUser();
```

### React

- Use functional components with hooks
- Prefer `const` arrow functions
- Use `forwardRef` for DOM components
- Destructure props
- Use `React.FC` sparingly (prefer inference)

```typescript
// Good
interface ButtonProps {
  variant?: 'primary' | 'secondary';
  children: React.ReactNode;
  onClick?: () => void;
}

export const Button = ({ variant = 'primary', children, onClick }: ButtonProps) => {
  return <button onClick={onClick}>{children}</button>;
};
```

### Imports

```typescript
// External first
import React from 'react';
import { Button } from '@radix-ui/react-button';

// Internal with path aliases
import { cn } from '@/utils/helpers';
import { Button as UIBButton } from '@/components/ui/button';

// Relative last
import './Button.css';
```

### Naming Conventions

| Type | Convention | Example |
|------|------------|---------|
| Components | PascalCase | `UserProfile.tsx` |
| Hooks | camelCase + `use` | `useAuth.ts` |
| Utilities | camelCase | `formatDate.ts` |
| Types | PascalCase | `User.ts` |
| Constants | UPPER_SNAKE_CASE | `API_ENDPOINTS.ts` |
| Files | kebab-case | `user-profile.tsx` |

## Component Development

### Base UI Components

Located in `src/components/ui/` - shadcn/ui patterns:

```typescript
// Button.tsx
import { forwardRef } from 'react';
import { cva, VariantProps } from 'class-variance-authority';
import { cn } from '@/utils/helpers';

const buttonVariants = cva(
  'inline-flex items-center justify-center rounded-md text-sm font-medium',
  {
    variants: {
      variant: {
        default: 'bg-primary text-primary-foreground hover:bg-primary/90',
        destructive: 'bg-destructive text-destructive-foreground hover:bg-destructive/90',
        outline: 'border border-input bg-background hover:bg-accent',
      },
      size: {
        default: 'h-10 px-4 py-2',
        sm: 'h-9 rounded-md px-3',
        lg: 'h-11 rounded-md px-8',
      },
    },
    defaultVariants: { variant: 'default', size: 'default' },
  }
);

export interface ButtonProps
  extends React.ButtonHTMLAttributes<HTMLButtonElement>,
    VariantProps<typeof buttonVariants> {}

const Button = forwardRef<HTMLButtonElement, ButtonProps>(
  ({ className, variant, size, ...props }, ref) => (
    <button
      ref={ref}
      className={cn(buttonVariants({ variant, size, className }))}
      {...props}
    />
  )
);
Button.displayName = 'Button';

export { Button, buttonVariants };
```

### Feature Components

Located in `src/features/{feature}/components/`:

```typescript
// features/chat/components/MessageList.tsx
interface MessageListProps {
  messages: Message[];
  onSend: (content: string) => void;
}

export function MessageList({ messages, onSend }: MessageListProps) {
  // Component logic
}
```

### Component Checklist

- [ ] TypeScript interfaces for props
- [ ] `forwardRef` for DOM elements
- [ ] `cn()` for class composition
- [ ] `cva()` for variants
- [ ] Accessibility (ARIA, keyboard)
- [ ] Responsive design
- [ ] Dark mode support
- [ ] Loading/error states
- [ ] Unit tests
- [ ] Storybook story

## State Management

### React Query (Server State)

```typescript
// hooks/api/useConversations.ts
export function useConversations(orgId: string) {
  return useQuery({
    queryKey: queryKeys.chat.conversations(orgId),
    queryFn: () => apiClient.get<Conversation[]>(`/orgs/${orgId}/conversations`),
    enabled: !!orgId,
  });
}

// Mutation with optimistic update
export function useCreateConversation(orgId: string) {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: (data: CreateConversationInput) => 
      apiClient.post<Conversation>(`/orgs/${orgId}/conversations`, data),
    onMutate: async (newConversation) => {
      await queryClient.cancelQueries({ queryKey: queryKeys.chat.conversations(orgId) });
      const previous = queryClient.getQueryData(queryKeys.chat.conversations(orgId));
      queryClient.setQueryData(queryKeys.chat.conversations(orgId), (old) => 
        [...(old || []), { ...newConversation, id: 'temp', optimistic: true }]
      );
      return { previous };
    },
    onError: (err, variables, context) => {
      queryClient.setQueryData(queryKeys.chat.conversations(orgId), context?.previous);
    },
    onSettled: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.chat.conversations(orgId) });
    },
  });
}
```

### Zustand (Client State)

```typescript
// lib/store/uiStore.ts
import { create } from 'zustand';

interface UIState {
  sidebarOpen: boolean;
  theme: 'light' | 'dark' | 'system';
  toggleSidebar: () => void;
  setTheme: (theme: 'light' | 'dark' | 'system') => void;
}

export const useUIStore = create<UIState>((set) => ({
  sidebarOpen: true,
  theme: 'system',
  toggleSidebar: () => set((state) => ({ sidebarOpen: !state.sidebarOpen })),
  setTheme: (theme) => set({ theme }),
}));
```

### When to Use What

| State Type | Solution | Examples |
|------------|----------|----------|
| Server data | React Query | Users, conversations, queries |
| Client UI | Zustand | Theme, sidebar, modals |
| Form | React Hook Form | Login, settings, create forms |
| URL | Next.js Router | Filters, pagination, tabs |

## API Integration

### API Client Usage

```typescript
// services/chatService.ts
import { apiClient } from '@/lib/api/client';

export const chatService = {
  async getConversations(orgId: string) {
    return apiClient.get<Conversation[]>(`/organizations/${orgId}/conversations`);
  },

  async createConversation(orgId: string, data: CreateConversationInput) {
    return apiClient.post<Conversation>(`/organizations/${orgId}/conversations`, data);
  },

  async uploadFile(file: File, onProgress?: (progress: number) => void) {
    return apiClient.upload<FileResponse>('/files', [{ file, fieldName: 'file' }], {}, {
      onUploadProgress: onProgress,
    });
  },
};
```

### Error Handling

```typescript
try {
  const response = await apiClient.get<User>('/user/profile');
  // Handle success
} catch (error) {
  if (error instanceof ApiError) {
    switch (error.code) {
      case 'UNAUTHORIZED':
        // Redirect to login
        break;
      case 'VALIDATION_ERROR':
        // Show field errors
        break;
      default:
        // Show generic error
        toast.error(error.message);
    }
  }
}
```

## Testing

### Unit Test Example

```typescript
// components/ui/button.test.tsx
import { render, screen, fireEvent } from '@testing-library/react';
import { Button } from './button';

describe('Button', () => {
  it('renders children', () => {
    render(<Button>Click me</Button>);
    expect(screen.getByRole('button', { name: 'Click me' })).toBeInTheDocument();
  });

  it('calls onClick handler', () => {
    const handleClick = vi.fn();
    render(<Button onClick={handleClick}>Click me</Button>);
    fireEvent.click(screen.getByRole('button'));
    expect(handleClick).toHaveBeenCalledTimes(1);
  });

  it('applies variant classes', () => {
    render(<Button variant="destructive">Delete</Button>);
    expect(screen.getByRole('button')).toHaveClass('bg-destructive');
  });
});
```

### Hook Test Example

```typescript
// hooks/useDebounce.test.ts
import { renderHook, act } from '@testing-library/react';
import { useDebounce } from './useDebounce';

describe('useDebounce', () => {
  beforeEach(() => vi.useFakeTimers());
  afterEach(() => vi.useRealTimers());

  it('debounces value', () => {
    const { result, rerender } = renderHook(({ value }) => useDebounce(value, 500), {
      initialProps: { value: 'initial' },
    });

    expect(result.current).toBe('initial');

    rerender({ value: 'updated' });
    expect(result.current).toBe('initial');

    act(() => vi.advanceTimersByTime(500));
    expect(result.current).toBe('updated');
  });
});
```

### E2E Test Example

```typescript
// e2e/auth.spec.ts
import { test, expect } from '@playwright/test';

test('user can login', async ({ page }) => {
  await page.goto('/auth/login');
  await page.fill('[name="email"]', 'test@example.com');
  await page.fill('[name="password"]', 'password123');
  await page.click('button[type="submit"]');
  await expect(page).toHaveURL('/dashboard');
});
```

## Accessibility

### Required Attributes

```typescript
// Buttons
<button aria-label="Close dialog" aria-expanded={isOpen}>

// Inputs
<input 
  id="email" 
  aria-describedby="email-error" 
  aria-invalid={!!error}
  aria-required={required}
/>

// Live regions
<div role="status" aria-live="polite" aria-atomic="true">
  {message}
</div>
```

### Focus Management

```typescript
// Trap focus in modal
useEffect(() => {
  const handleKeyDown = (e: KeyboardEvent) => {
    if (e.key === 'Tab') {
      // Trap focus logic
    }
  };
  document.addEventListener('keydown', handleKeyDown);
  return () => document.removeEventListener('keydown', handleKeyDown);
}, []);
```

### Color Contrast

- Minimum 4.5:1 for normal text
- Minimum 3:1 for large text
- Test with tools like axe-core

## Performance

### Code Splitting

```typescript
// Dynamic import for heavy components
const HeavyChart = dynamic(() => import('./HeavyChart'), {
  loading: () => <ChartSkeleton />,
  ssr: false,
});
```

### Memoization

```typescript
// Memoize expensive computations
const sortedData = useMemo(() => 
  data.sort((a, b) => b.date - a.date), 
  [data]
);

// Memoize callbacks
const handleClick = useCallback((id: string) => {
  // handler logic
}, [dependency]);

// Memoize components
const MemoizedRow = memo(Row);
```

### Virtualization

```typescript
// For large lists
import { FixedSizeList as List } from 'react-window';

<List
  height={600}
  itemCount={items.length}
  itemSize={50}
  width="100%"
>
  {Row}
</List>
```

## Git Workflow

### Branch Naming

```
feature/{ticket-id}-short-description
fix/{ticket-id}-short-description
refactor/{ticket-id}-short-description
docs/{ticket-id}-short-description
```

### Commit Messages

Follow Conventional Commits:

```
feat: add user avatar component
fix: resolve hydration mismatch in sidebar
refactor: extract useAuth hook
docs: update API integration guide
test: add unit tests for Button component
chore: update dependencies
```

### Pull Request Template

```markdown
## Description
Brief description of changes

## Type of Change
- [ ] Bug fix
- [ ] New feature
- [ ] Breaking change
- [ ] Documentation update

## Testing
- [ ] Unit tests pass
- [ ] Integration tests pass
- [ ] E2E tests pass
- [ ] Manual testing completed

## Checklist
- [ ] Code follows style guide
- [ ] Self-review completed
- [ ] TypeScript compiles
- [ ] No console errors
- [ ] Accessibility checked
```

## Debugging

### React DevTools

- Install React DevTools browser extension
- Use Components tab for props/state
- Use Profiler for performance

### React Query DevTools

- Included in development
- View cache, mutations, queries
- Time-travel debugging

### Network Tab

- Check API requests/responses
- Verify headers (Authorization, X-Request-ID)
- Monitor timing

### Console Logging

```typescript
// Development only
if (process.env.NODE_ENV === 'development') {
  console.debug('[API]', method, url, data);
}
```

### Common Issues

1. **Hydration Mismatch**
   - Use `suppressHydrationWarning` sparingly
   - Ensure server/client render same content
   - Use `useEffect` for client-only code

2. **Type Errors**
   - Run `npm run type-check`
   - Check `tsconfig.json` paths
   - Verify `@/` aliases

3. **Styling Issues**
   - Check Tailwind class order
   - Verify CSS variable values
   - Check dark mode classes

---

*Last Updated: 2024*
*Version: 0.1.0*