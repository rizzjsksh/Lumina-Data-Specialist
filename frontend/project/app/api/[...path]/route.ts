import { NextRequest, NextResponse } from 'next/server';

// Helper to get auth headers
function getAuthHeaders(request: NextRequest) {
  const accessToken = request.cookies.get('access_token')?.value;
  return accessToken ? { Authorization: `Bearer ${accessToken}` } : {};
}

function buildForwardHeaders(request: NextRequest, options: RequestInit = {}) {
  const headers = new Headers(options.headers);
  const authHeaders = getAuthHeaders(request);

  headers.set('Content-Type', 'application/json');

  Object.entries(authHeaders).forEach(([key, value]) => {
    if (value) {
      headers.set(key, value);
    }
  });

  return headers;
}

// Helper to forward response with cookies
async function proxyRequest(
  request: NextRequest,
  backendUrl: string,
  options: RequestInit = {}
) {
  const authHeaders = getAuthHeaders(request);
  
  const response = await fetch(`${process.env.NEXT_PUBLIC_API_URL || 'http://127.0.0.1:8000'}${backendUrl}`, {
    ...options,
    headers: buildForwardHeaders(request, options),
  });

  const data = await response.json().catch(() => ({}));
  
  const nextResponse = NextResponse.json(data, { status: response.status });
  
  // Forward cookies from backend if any
  const setCookie = response.headers.get('set-cookie');
  if (setCookie) {
    nextResponse.headers.set('set-cookie', setCookie);
  }

  return nextResponse;
}

// ============================================================================
// Auth Routes
// ============================================================================

export async function POST_login(request: NextRequest) {
  try {
    const body = await request.json();
    const { email, password } = body;

    if (!email || !password) {
      return NextResponse.json(
        { success: false, error: { code: 'validation_error', message: 'Email and password required', status: 400 } },
        { status: 400 }
      );
    }

    const response = await fetch(`${process.env.NEXT_PUBLIC_API_URL || 'http://127.0.0.1:8000'}/auth/login`, {
      method: 'POST',
      headers: new Headers({ 'Content-Type': 'application/json' }),
      body: JSON.stringify({ email, password }),
    });

    const data = await response.json();

    if (!response.ok) {
      return NextResponse.json(data, { status: response.status });
    }

    // Set cookies for tokens
    const nextResponse = NextResponse.json(data);
    
    if (data.data?.access_token) {
      nextResponse.cookies.set('access_token', data.data.access_token, {
        httpOnly: true,
        secure: process.env.NODE_ENV === 'production',
        sameSite: 'lax',
        maxAge: data.data.expires_in || 1800,
        path: '/',
      });
    }

    if (data.data?.refresh_token) {
      nextResponse.cookies.set('refresh_token', data.data.refresh_token, {
        httpOnly: true,
        secure: process.env.NODE_ENV === 'production',
        sameSite: 'lax',
        maxAge: 60 * 60 * 24 * 7, // 7 days
        path: '/',
      });
    }

    return nextResponse;
  } catch (error) {
    console.error('Login error:', error);
    return NextResponse.json(
      { success: false, error: { code: 'internal_error', message: 'Login failed', status: 500 } },
      { status: 500 }
    );
  }
}

export async function POST_register(request: NextRequest) {
  try {
    const body = await request.json();
    const { email, password, full_name } = body;

    if (!email || !password || !full_name) {
      return NextResponse.json(
        { success: false, error: { code: 'validation_error', message: 'All fields required', status: 400 } },
        { status: 400 }
      );
    }

    const response = await fetch(`${process.env.NEXT_PUBLIC_API_URL || 'http://127.0.0.1:8000'}/auth/register`, {
      method: 'POST',
      headers: new Headers({ 'Content-Type': 'application/json' }),
      body: JSON.stringify({ email, password, full_name }),
    });

    const data = await response.json();

    if (!response.ok) {
      return NextResponse.json(data, { status: response.status });
    }

    const nextResponse = NextResponse.json(data);
    
    if (data.data?.access_token) {
      nextResponse.cookies.set('access_token', data.data.access_token, {
        httpOnly: true,
        secure: process.env.NODE_ENV === 'production',
        sameSite: 'lax',
        maxAge: data.data.expires_in || 1800,
        path: '/',
      });
    }

    if (data.data?.refresh_token) {
      nextResponse.cookies.set('refresh_token', data.data.refresh_token, {
        httpOnly: true,
        secure: process.env.NODE_ENV === 'production',
        sameSite: 'lax',
        maxAge: 60 * 60 * 24 * 7,
        path: '/',
      });
    }

    return nextResponse;
  } catch (error) {
    console.error('Register error:', error);
    return NextResponse.json(
      { success: false, error: { code: 'internal_error', message: 'Registration failed', status: 500 } },
      { status: 500 }
    );
  }
}

export async function POST_logout(request: NextRequest) {
  try {
    const refreshToken = request.cookies.get('refresh_token')?.value;

    // Call backend logout
    if (refreshToken) {
      await fetch(`${process.env.NEXT_PUBLIC_API_URL || 'http://127.0.0.1:8000'}/auth/logout`, {
        method: 'POST',
        headers: new Headers({ Authorization: `Bearer ${refreshToken}` }),
      });
    }

    const response = NextResponse.json({ success: true, message: 'Logged out successfully' });
    response.cookies.delete('access_token');
    response.cookies.delete('refresh_token');
    return response;
  } catch (error) {
    console.error('Logout error:', error);
    const response = NextResponse.json({ success: true, message: 'Logged out' });
    response.cookies.delete('access_token');
    response.cookies.delete('refresh_token');
    return response;
  }
}

export async function POST_refresh(request: NextRequest) {
  try {
    const refreshToken = request.cookies.get('refresh_token')?.value;

    if (!refreshToken) {
      return NextResponse.json(
        { success: false, error: { code: 'unauthorized', message: 'No refresh token', status: 401 } },
        { status: 401 }
      );
    }

    const response = await fetch(`${process.env.NEXT_PUBLIC_API_URL || 'http://127.0.0.1:8000'}/auth/refresh`, {
      method: 'POST',
      headers: new Headers({ Authorization: `Bearer ${refreshToken}` }),
    });

    const data = await response.json();

    if (!response.ok) {
      const nextResponse = NextResponse.json(data, { status: response.status });
      nextResponse.cookies.delete('access_token');
      nextResponse.cookies.delete('refresh_token');
      return nextResponse;
    }

    const nextResponse = NextResponse.json(data);
    
    if (data.data?.access_token) {
      nextResponse.cookies.set('access_token', data.data.access_token, {
        httpOnly: true,
        secure: process.env.NODE_ENV === 'production',
        sameSite: 'lax',
        maxAge: data.data.expires_in || 1800,
        path: '/',
      });
    }

    if (data.data?.refresh_token) {
      nextResponse.cookies.set('refresh_token', data.data.refresh_token, {
        httpOnly: true,
        secure: process.env.NODE_ENV === 'production',
        sameSite: 'lax',
        maxAge: 60 * 60 * 24 * 7,
        path: '/',
      });
    }

    return nextResponse;
  } catch (error) {
    console.error('Refresh error:', error);
    const nextResponse = NextResponse.json(
      { success: false, error: { code: 'internal_error', message: 'Token refresh failed', status: 500 } },
      { status: 500 }
    );
    nextResponse.cookies.delete('access_token');
    nextResponse.cookies.delete('refresh_token');
    return nextResponse;
  }
}

// ============================================================================
// Generic Proxy for All Other Routes
// ============================================================================

async function handleProxy(request: NextRequest, backendPath: string) {
  const authHeaders = getAuthHeaders(request);
  const method = request.method;
  const body = method !== 'GET' && method !== 'HEAD' ? await request.text() : undefined;

  try {
    const response = await fetch(`${process.env.NEXT_PUBLIC_API_URL || 'http://127.0.0.1:8000'}${backendPath}`, {
      method,
      headers: buildForwardHeaders(request, {
        headers: {
          'Content-Type': 'application/json',
        },
      }),
      body,
    });

    const data = await response.json().catch(() => ({}));
    return NextResponse.json(data, { status: response.status });
  } catch (error) {
    console.error(`Proxy error for ${backendPath}:`, error);
    return NextResponse.json(
      { success: false, error: { code: 'proxy_error', message: 'Backend unavailable', status: 502 } },
      { status: 502 }
    );
  }
}

// Export all HTTP methods
export async function GET(request: NextRequest, { params }: { params: { path: string[] } }) {
  const path = '/' + (params?.path?.join('/') || '');
  return handleProxy(request, path);
}

export async function POST(request: NextRequest, { params }: { params: { path: string[] } }) {
  const path = '/' + (params?.path?.join('/') || '');
  
  if (path === '/auth/login') {
    return POST_login(request);
  } else if (path === '/auth/register') {
    return POST_register(request);
  } else if (path === '/auth/logout') {
    return POST_logout(request);
  } else if (path === '/auth/refresh') {
    return POST_refresh(request);
  }
  
  return handleProxy(request, path);
}

export async function PUT(request: NextRequest, { params }: { params: { path: string[] } }) {
  const path = '/' + (params?.path?.join('/') || '');
  return handleProxy(request, path);
}

export async function PATCH(request: NextRequest, { params }: { params: { path: string[] } }) {
  const path = '/' + (params?.path?.join('/') || '');
  return handleProxy(request, path);
}

export async function DELETE(request: NextRequest, { params }: { params: { path: string[] } }) {
  const path = '/' + (params?.path?.join('/') || '');
  return handleProxy(request, path);
}