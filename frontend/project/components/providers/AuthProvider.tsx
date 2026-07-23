'use client';

import { createContext, useContext, useEffect, useState, ReactNode } from 'react';
import { authApi } from '@/lib/api/client';

interface User {
  id: string;
  email: string;
  full_name: string;
  organization_id: string;
  role: string;
  plan: string;
}

interface AuthContextType {
  user: User | null;
  loading: boolean;
  error: Error | null;
  signIn: (email: string, password: string) => Promise<{ data: any; error: Error | null }>;
  signUp: (email: string, password: string, fullName: string) => Promise<{ data: any; error: Error | null }>;
  signOut: () => Promise<{ error: Error | null }>;
  resetPassword: (email: string) => Promise<{ error: Error | null }>;
  updatePassword: (newPassword: string) => Promise<{ error: Error | null }>;
  resendVerification: (email: string) => Promise<{ error: Error | null }>;
  getAccessToken: () => Promise<string | null>;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<Error | null>(null);

  // Initialize auth state by checking with FastAPI
  useEffect(() => {
    let mounted = true;

    const initializeAuth = async () => {
      try {
        const isAuth = await authApi.isAuthenticated();
        if (mounted && isAuth) {
          // Get user details from FastAPI
          const response = await fetch(`${process.env.NEXT_PUBLIC_API_URL}/auth/me`, {
            credentials: 'include',
          });
          if (response.ok) {
            const userData = await response.json();
            setUser(userData);
          }
        }
        if (mounted) {
          setLoading(false);
        }
      } catch (err) {
        if (mounted) {
          setError(err as Error);
          setLoading(false);
        }
      }
    };

    initializeAuth();
  }, []);

  const signIn = async (email: string, password: string) => {
    setError(null);
    try {
      const { data, error } = await authApi.login(email, password);
      if (error) throw error;
      if (mounted) {
        setUser(data?.user ?? null);
      }
      return { data, error: null };
    } catch (err) {
      const error = err as Error;
      if (mounted) setError(error);
      return { data: null, error };
    }
  };

  const signUp = async (email: string, password: string, fullName: string) => {
    setError(null);
    try {
      const { data, error } = await authApi.register(email, password, fullName);
      if (error) throw error;
      if (mounted) {
        setUser(data?.user ?? null);
      }
      return { data, error: null };
    } catch (err) {
      const error = err as Error;
      if (mounted) setError(error);
      return { data: null, error };
    }
  };

  const signOut = async () => {
    setError(null);
    try {
      await authApi.logout();
      if (mounted) {
        setUser(null);
      }
      return { error: null };
    } catch (err) {
      const error = err as Error;
      if (mounted) setError(error);
      return { error };
    }
  };

  const resetPassword = async (email: string) => {
    setError(null);
    try {
      await authApi.forgotPassword(email);
      return { error: null };
    } catch (err) {
      const error = err as Error;
      if (mounted) setError(error);
      return { error };
    }
  };

  const updatePassword = async (newPassword: string) => {
    setError(null);
    try {
      await authApi.resetPassword(newPassword);
      return { error: null };
    } catch (err) {
      const error = err as Error;
      if (mounted) setError(error);
      return { error };
    }
  };

  const resendVerification = async (email: string) => {
    setError(null);
    try {
      // This would call a FastAPI endpoint to resend verification
      await authApi.forgotPassword(email); // Reuse forgot password for now
      return { error: null };
    } catch (err) {
      const error = err as Error;
      if (mounted) setError(error);
      return { error };
    }
  };

  const getAccessToken = async () => {
    // With HttpOnly cookies, tokens are sent automatically
    // This is kept for backward compatibility
    return null;
  };

  const value: AuthContextType = {
    user,
    loading,
    error,
    signIn,
    signUp,
    signOut,
    resetPassword,
    updatePassword,
    resendVerification,
    getAccessToken,
  };

  return (
    <AuthContext.Provider value={value}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuthContext() {
  const context = useContext(AuthContext);
  if (context === undefined) {
    throw new Error('useAuthContext must be used within an AuthProvider');
  }
  return context;
}

// Export hooks for specific use cases
export function useUser() {
  const { user } = useAuthContext();
  return user;
}

export function useAuthLoading() {
  const { loading } = useAuthContext();
  return loading;
}

export function useAuthError() {
  const { error } = useAuthContext();
  return error;
}