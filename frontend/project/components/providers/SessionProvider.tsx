'use client';

import { Session } from '@supabase/supabase-js';
import { createBrowserClient } from '@supabase/auth-helpers-nextjs';
import { useEffect, useState, ReactNode } from 'react';

interface SessionProviderProps {
  children: ReactNode;
}

/**
 * SessionProvider
 * 
 * Handles session persistence and restoration across page navigations.
 * Works with the Supabase middleware to automatically refresh tokens.
 */
export function SessionProvider({ children }: SessionProviderProps) {
  const [session, setSession] = useState<Session | null>(null);
  const [loading, setLoading] = useState(true);

  const supabase = createBrowserClient(
    process.env.NEXT_PUBLIC_SUPABASE_URL!,
    process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY!
  );

  useEffect(() => {
    let mounted = true;

    const initializeSession = async () => {
      try {
        const { data: { session } } = await supabase.auth.getSession();
        if (mounted) {
          setSession(session);
        }
      } catch (error) {
        console.error('Session initialization error:', error);
      } finally {
        if (mounted) {
          setLoading(false);
        }
      }
    };

    initializeSession();

    // Listen for auth state changes
    const { data: { subscription } } = supabase.auth.onAuthStateChange(
      async (event, session) => {
        if (mounted) {
          setSession(session);
        }
      }
    );

    return () => {
      mounted = false;
      subscription.unsubscribe();
    };
  }, [supabase]);

  // The session is managed by Supabase middleware and auth-helpers
  // This provider just exposes the session state for components that need it
  return (
    <div>
      {children}
    </div>
  );
}

/**
 * Hook to access the current session
 */
export function useSession() {
  // In a real implementation-specific - use useAuth() from AuthProvider instead
  return { session: null, loading: true };
}