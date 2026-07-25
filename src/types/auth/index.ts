// @/types/auth/index.ts
import type { User, Session } from '@supabase/supabase-js';

export type { User, Session };

export interface AuthState {
  user: User | null;
  session: Session | null;
  isLoading: boolean;
  isAuthenticated: boolean;
}

export interface AuthContextValue extends AuthState {
  signIn: (email: string, password: string) => Promise<{ user: User | null; session: Session | null; error: Error | null }>;
  signUp: (email: string, password: string, metadata?: Record<string, unknown>) => Promise<{ user: User | null; session: Session | null; error: Error | null }>;
  signInWithOAuth: (provider: 'github' | 'google' | 'azure' | 'gitlab') => Promise<{ error: Error | null }>;
  signOut: () => Promise<{ error: Error | null }>;
  resetPassword: (email: string) => Promise<{ error: Error | null }>;
  updatePassword: (password: string) => Promise<{ error: Error | null }>;
  updateUser: (metadata: Record<string, unknown>) => Promise<{ user: User | null; error: Error | null }>;
  refreshSession: () => Promise<{ session: Session | null; error: Error | null }>;
}

export interface LoginCredentials {
  email: string;
  password: string;
  rememberMe?: boolean;
}

export interface SignupCredentials {
  email: string;
  password: string;
  confirmPassword: string;
  fullName?: string;
  organizationName?: string;
  acceptTerms: boolean;
}

export interface ResetPasswordRequest {
  email: string;
}

export interface UpdatePasswordRequest {
  password: string;
  confirmPassword: string;
}

export interface OAuthProvider {
  id: 'github' | 'google' | 'azure' | 'gitlab';
  name: string;
  icon: string;
}

export const OAUTH_PROVIDERS: OAuthProvider[] = [
  { id: 'github', name: 'GitHub', icon: 'github' },
  { id: 'google', name: 'Google', icon: 'google' },
  { id: 'azure', name: 'Microsoft', icon: 'microsoft' },
  { id: 'gitlab', name: 'GitLab', icon: 'gitlab' },
];

export interface AuthError {
  code: string;
  message: string;
  status?: number;
}

export const AUTH_ERROR_CODES = {
  INVALID_CREDENTIALS: 'INVALID_CREDENTIALS',
  EMAIL_NOT_CONFIRMED: 'EMAIL_NOT_CONFIRMED',
  USER_ALREADY_EXISTS: 'USER_ALREADY_EXISTS',
  WEAK_PASSWORD: 'WEAK_PASSWORD',
  NETWORK_ERROR: 'NETWORK_ERROR',
  SESSION_EXPIRED: 'SESSION_EXPIRED',
  OAUTH_ERROR: 'OAUTH_ERROR',
  RATE_LIMITED: 'RATE_LIMITED',
} as const;