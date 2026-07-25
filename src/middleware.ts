// @/middleware.ts
import { createServerClient, type CookieOptions } from '@supabase/ssr';
import { NextResponse, type NextRequest } from 'next/server';
import { getSupabaseConfig } from '@/config/env';

const { url, anonKey } = getSupabaseConfig();

const publicPaths = [
  '/',
  '/auth/login',
  '/auth/signup',
  '/auth/callback',
  '/auth/reset-password',
  '/auth/forgot-password',
  '/auth/verify-email',
  '/api/health',
  '/api/webhooks',
];

const authPaths = [
  '/auth/login',
  '/auth/signup',
  '/auth/reset-password',
  '/auth/forgot-password',
];

const isPublicPath = (path: string): boolean => {
  return publicPaths.some(publicPath => 
    path === publicPath || path.startsWith(`${publicPath}/`)
  );
};

const isAuthPath = (path: string): boolean => {
  return authPaths.some(authPath => path === authPath || path.startsWith(`${authPath}/`));
};

export async function middleware(request: NextRequest) {
  let supabaseResponse = NextResponse.next({
    request,
  });

  const supabase = createServerClient(url, anonKey, {
    cookies: {
      getAll() {
        return request.cookies.getAll();
      },
      setAll(cookiesToSet) {
        cookiesToSet.forEach(({ name, value, options }) => {
          request.cookies.set(name, value);
          supabaseResponse.cookies.set(name, value, options);
        });
      },
    },
  });

  // Refresh session if expired - required for Server Components
  const { data: { session } } = await supabase.auth.getSession();

  const pathname = request.nextUrl.pathname;

  // Allow public paths
  if (isPublicPath(pathname)) {
    return supabaseResponse;
  }

  // Redirect authenticated users away from auth pages
  if (isAuthPath(pathname) && session) {
    const redirectUrl = request.nextUrl.searchParams.get('redirect') || '/dashboard';
    return NextResponse.redirect(new URL(redirectUrl, request.url));
  }

  // Redirect unauthenticated users to login
  if (!session) {
    const redirectUrl = new URL('/auth/login', request.url);
    redirectUrl.searchParams.set('redirect', pathname);
    return NextResponse.redirect(redirectUrl);
  }

  // Add user info to headers for downstream use
  supabaseResponse.headers.set('x-user-id', session.user.id);
  supabaseResponse.headers.set('x-user-email', session.user.email || '');

  return supabaseResponse;
}

export const config = {
  matcher: [
    /*
     * Match all request paths except for the ones starting with:
     * - _next/static (static files)
     * - _next/image (image optimization files)
     * - favicon.ico (favicon file)
     * - public folder
     */
    '/((?!_next/static|_next/image|favicon.ico|public|.*\\.(?:svg|png|jpg|jpeg|gif|webp)$).*)',
  ],
};