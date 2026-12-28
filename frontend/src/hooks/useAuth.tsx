import React, { createContext, useContext, useEffect, useState } from 'react'
import { api, getStoredToken, setStoredToken } from '@/services/api'
import type { User } from '@/types'

interface AuthContextValue {
  user: User | null
  isLoading: boolean
  isAdmin: boolean
  login: (email: string, password: string, rememberMe?: boolean) => Promise<void>
  register: (payload: {
    email: string
    full_name: string
    password: string
    organization: string
  }) => Promise<void>
  logout: () => void
  hasPermission: (perm: string) => boolean
}

const AuthContext = createContext<AuthContextValue | null>(null)

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null)
  const [isLoading, setIsLoading] = useState(true)

  useEffect(() => {
    const token = getStoredToken()
    if (!token) {
      setIsLoading(false)
      return
    }
    api
      .me()
      .then((u) => setUser(u))
      .catch(() => {
        setStoredToken(null)
        setUser(null)
      })
      .finally(() => setIsLoading(false))
  }, [])

  const login = async (email: string, password: string, rememberMe = true) => {
    const res = await api.login(email, password, rememberMe)
    setStoredToken(res.access_token, rememberMe)
    setUser(res.user)
  }

  const register = async (payload: {
    email: string
    full_name: string
    password: string
    organization: string
  }) => {
    const res = await api.register(payload)
    setStoredToken(res.access_token, true)
    setUser(res.user)
  }

  const logout = () => {
    setStoredToken(null)
    setUser(null)
  }

  const hasPermission = (perm: string) => Boolean(user?.permissions?.includes(perm))
  const isAdmin = user?.role_name === 'ADMIN'

  return (
    <AuthContext.Provider
      value={{ user, isLoading, isAdmin, login, register, logout, hasPermission }}
    >
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider')
  return ctx
}
