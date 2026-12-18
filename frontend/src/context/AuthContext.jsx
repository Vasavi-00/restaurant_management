import { createContext, useCallback, useEffect, useMemo, useState } from 'react'
import { authService } from '../services/authService'
import {
  clearAuthSession,
  getAccessToken,
  getEffectiveRole,
  getRefreshToken,
  getStoredUser,
  setAuthSession,
  updateStoredUser,
} from '../utils/authStorage'

export const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => getStoredUser())
  const [isLoading, setIsLoading] = useState(() => Boolean(getAccessToken() || getRefreshToken()))

  const clearSessionState = useCallback(() => {
    clearAuthSession()
    setUser(null)
  }, [])

  const refreshProfile = useCallback(async () => {
    const profile = await authService.getProfile()
    updateStoredUser(profile)
    setUser(profile)
    return profile
  }, [])

  useEffect(() => {
    const handleSessionExpired = () => {
      clearSessionState()
    }
    window.addEventListener('auth:session-expired', handleSessionExpired)
    return () => window.removeEventListener('auth:session-expired', handleSessionExpired)
  }, [clearSessionState])

  useEffect(() => {
    let active = true

    async function bootstrapSession() {
      const hasToken = Boolean(getAccessToken() || getRefreshToken())
      if (!hasToken) {
        if (active) setIsLoading(false)
        return
      }

      try {
        const profile = await authService.getProfile()
        if (active) {
          updateStoredUser(profile)
          setUser(profile)
        }
      } catch {
        if (active) {
          clearSessionState()
        }
      } finally {
        if (active) setIsLoading(false)
      }
    }

    bootstrapSession()
    return () => {
      active = false
    }
  }, [clearSessionState])

  const login = useCallback(async (credentials) => {
    const data = await authService.login(credentials)
    setAuthSession({
      access: data.access,
      refresh: data.refresh,
      user: data.user,
    })
    setUser(data.user)
    return data.user
  }, [])

  const register = useCallback(async (payload, accountType = 'customer') => {
    let data
    if (accountType === 'partner') {
      data = await authService.registerPartner(payload)
    } else if (accountType === 'delivery') {
      data = await authService.registerDelivery(payload)
    } else {
      data = await authService.register(payload)
    }
    setAuthSession({
      access: data.access,
      refresh: data.refresh,
      user: data.user,
    })
    setUser(data.user)
    return data.user
  }, [])

  const logout = useCallback(async () => {
    try {
      const refresh = getRefreshToken()
      if (getAccessToken() && refresh) {
        await authService.logout(refresh)
      }
    } catch {
      // Ignore network/token errors when clearing client session
    } finally {
      clearSessionState()
    }
  }, [clearSessionState])

  const updateProfile = useCallback(async (payload) => {
    const updated = await authService.updateProfile(payload)
    updateStoredUser(updated)
    setUser(updated)
    return updated
  }, [])

  const value = useMemo(
    () => ({
      user,
      role: getEffectiveRole(user),
      isAuthenticated: Boolean(user && (getAccessToken() || getRefreshToken())),
      isLoading,
      login,
      register,
      logout,
      refreshProfile,
      updateProfile,
    }),
    [user, isLoading, login, register, logout, refreshProfile, updateProfile],
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

