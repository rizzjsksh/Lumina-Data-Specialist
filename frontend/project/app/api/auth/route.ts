import { NextRequest, NextResponse } from 'next/server';

/**
 * Auth API route stub.
 *
 * The app uses the catch-all proxy at /api/[...path] for browser requests,
 * so this route simply provides a stable endpoint for the auth namespace.
 */

export async function POST(request: NextRequest) {
  return NextResponse.json(
    {
      success: false,
      error: {
        code: 'not_configured',
        message: 'Use the proxy endpoint at /api/[...path] for backend auth requests.',
        status: 404,
      },
    },
    { status: 404 }
  );
}