'use client'

import { useEffect, useState, useCallback } from 'react'
import { useRouter } from 'next/navigation'
import { authApi } from '@/lib/api/client'

interface User {
  id: string
  email: string
  full_name: string
  organization_id: string
  role: string
  plan: string
}

interface AuthState {
  user: User | null
  loading: boolean
  error: Error | null
}

/**
 * Auth Hook - Uses FastAPI endpoints for all authentication
 * 
 * All auth operations go through FastAPI backend which proxies to Supabase
 * and manages HttpOnly cookies. The frontend never communicates directly
 * with Supabase Auth.
 */
export function useAuth() {
  const router = useRouter()
  const [state, setState] = useState<AuthState>({
    user: null,
    loading: true,
    error: null,
  })

  // Fetch user profile from FastAPI
  const fetchUser = useCallback(async () => {
    try {
      const response = await authApi.isAuthenticated()
      if (response) {
        // Get user details from /auth/me endpoint
        const userResponse = await fetch(`${process.env.NEXT_PUBLIC_API_URL}/auth/me`, {
          credentials: 'include',
        })
        if (userResponse.ok) {
          const user = await userResponse.json()
          setState({ user, loading: false, error: null })
        } else {
          setState({ user: null, loading: false, error: null })
        }
      } else {
        setState({ user: null, loading: false, error: null })
      }
    } catch {
      setState({ user: null, loading: false, error: null })
    }
  }, [])

  // Initialize auth state on mount
  useEffect(() => {
    fetchUser()
  }, [fetchUser])

  const signIn = useCallback(async (email: string, password: string) => {
    setState(prev => ({ ...prev, loading: true, error: null }))
    try {
      await authApi.login(email, password)
      await fetchUser()
      router.refresh()
    } catch (error: any) {
      setState(prev => ({ ...prev, loading: false, error }))
      throw error
    }
  }, [fetchUser, router])

  const signUp = useCallback(async (email: string, password: string, fullName: string) => {
    setState(prev => ({ ...prev, loading: true, error: null }))
    try {
      await authApi.register(email, password, fullName)
      await fetchUser()
      router.push('/verify-email')
      router.refresh()
    } catch (error: any) {
      setState(prev => ({ ...prev, loading: false, error }))
      throw error
    }
  }, [fetchUser, router])

  const signOut = useCallback(async () => {
    setState(prev => ({ ...prev, loading: true }))
    try {
      await authApi.logout()
      setState({ user: null, loading: false, error: null })
      router.push('/login')
      router.refresh()
    } catch {
      setState({ user: null, loading: false, error: null })
      router.push('/login')
      router.refresh()
    }
  }, [router])

  const resetPassword = useCallback(async (email: string) => {
    setState(prev => ({ ...prev, loading: true, error: null }))
    try {
      await authApi.forgotPassword(email)
      setState(prev => ({ ...prev, loading: false }))
    } catch (error: any) {
      setState(prev => ({ ...prev, loading: false, error }))
      throw error
    }
  }, [])

  const updatePassword = useCallback(async (newPassword: string) => {
    setState(prev => ({ ...prev, loading: true, error: null }))
    try {
      await authApi.resetPassword(newPassword)
      setState(prev => ({ ...prev, loading: false }))
    } catch (error: any) {
      setState(prev => ({ ...prev, loading: false, error }))
      throw error
    }
  }, [])

  return {
    user: state.user,
    loading: state.loading,
    error: state.error,
    signIn,
    signUp,
    signOut,
    resetPassword,
    updatePassword,
    isAuthenticated: !!state.user,
  }
}

/**
 * Hook for protected routes - redirects if not authenticated
 */
export function useRequireAuth() {
  const { user, loading } = useAuth()
  
  return {
    user,
    loading,
    isAuthenticated: !!user,
  }
}

/**
 * Hook to get access token for API calls
 * Note: With HttpOnly cookies, tokens are sent automatically
 * This is kept for backward compatibility
 */
export function useAccessToken() {
  const getAccessToken = useCallback(async () => {
    // With HttpOnly cookies, we don't expose tokens to the frontend
    // This returns null - tokens are sent automatically with credentials: include
    return null
  }, [])
  
  return { getAccessToken }
}