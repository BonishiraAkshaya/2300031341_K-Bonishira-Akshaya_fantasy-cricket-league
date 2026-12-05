/**
 * Authentication state for the whole app.
 *
 * Stores the JWT in localStorage (via the API client), loads the current user
 * from `GET /api/auth/me` when the app starts (so a refresh keeps you logged
 * in), and exposes login/register/logout helpers. A 401 anywhere in the app
 * clears the user and returns them to the login screen.
 */
import { createContext, useContext, useEffect, useMemo, useState } from 'react'
import * as api from '../api'
import { getToken, setToken } from '../api/client'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(true)

  // Restore the session on first load if a token is present.
  useEffect(() => {
    let active = true
    async function restore() {
      if (!getToken()) {
        setLoading(false)
        return
      }
      try {
        const me = await api.getMe()
        if (active) setUser(me)
      } catch {
        setToken(null)
      } finally {
        if (active) setLoading(false)
      }
    }
    restore()
    return () => {
      active = false
    }
  }, [])

  // React to an expired/invalid token anywhere in the app.
  useEffect(() => {
    const onUnauthorized = () => {
      api.clearApiCache()
      setUser(null)
    }
    window.addEventListener('fc:unauthorized', onUnauthorized)
    return () => window.removeEventListener('fc:unauthorized', onUnauthorized)
  }, [])

  const value = useMemo(() => {
    const login = async (email, password) => {
      const data = await api.login(email, password)
      setToken(data.access_token)
      setUser(data.user)
      return data.user
    }

    const register = async (payload) => api.register(payload)

    const logout = () => {
      setToken(null)
      setUser(null)
      api.clearApiCache()
    }

    return {
      user,
      loading,
      isAuthenticated: Boolean(user),
      login,
      register,
      logout,
    }
  }, [user, loading])

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth() {
  const context = useContext(AuthContext)
  if (!context) {
    throw new Error('useAuth must be used inside an AuthProvider')
  }
  return context
}
