import { NextResponse } from 'next/server';
import type { NextRequest } from 'next/server';

// ============================================================================
// Protected Routes Middleware using FastAPI session cookies
// ============================================================================

const protectedRoutes = ['/app'];
const publicAuthRoutes = ['/login', '/register', '/forgot-password', '/reset-password', '/verify-email'];

export async function middleware(request: NextRequest) {
  const { pathname } = request.nextUrl;

  // Skip static files and API routes (except auth API)
  if (
    pathname.startsWith('/_next/') ||
    pathname.startsWith('/public/') ||
    pathname.startsWith('/images/') ||
    pathname === '/favicon.ico' ||
    (pathname.startsWith('/api/') && !pathname.startsWith('/api/auth/'))
  ) {
    return NextResponse.next();
  }

  const isProtectedRoute = protectedRoutes.some(route => pathname.startsWith(route));
  const isPublicAuthRoute = publicAuthRoutes.some(route => pathname === route || pathname.startsWith(route + '/'));

  // Check for FastAPI session cookie
  const hasSession = request.cookies.has('access_token');

  if (isProtectedRoute && !hasSession) {
    // No session - redirect to login
    const loginUrl = new URL('/login', request.url);
    loginUrl.searchParams.set('redirect', pathname);
    return NextResponse.redirect(loginUrl);
  }

  // NOTE: Do NOT redirect from /login to /app/chat just because cookie exists.
  // The cookie may be expired. Let the login page load and client-side code
  // handle auth validation via API calls. The axios 401 interceptor will
  // clear expired cookies and redirect to /login if needed.

  return NextResponse.next();
}

export const config = {
  matcher: [
    '/app/:path*',
    '/login',
    '/register',
    '/forgot-password',
    '/reset-password',
    '/verify-email',
    '/api/auth/:path*',
  ],
};