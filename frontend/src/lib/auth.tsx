import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react"
import { apiRoutes } from "@/api/routes"
import { api, clearToken, getToken, setToken } from "@/lib/api"
import type { AuthResponse, User } from "@/lib/types"

type AuthValue = {
  user: User | null
  ready: boolean
  loginWith: (result: AuthResponse) => void
  logout: () => void
  refresh: () => Promise<void>
}

const AuthContext = createContext<AuthValue | null>(null)

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null)
  const [ready, setReady] = useState(false)

  const refresh = useCallback(async () => {
    if (!getToken()) {
      setUser(null)
      setReady(true)
      return
    }
    try {
      setUser(await api<User>(apiRoutes.auth.me))
    } catch {
      clearToken()
      setUser(null)
    } finally {
      setReady(true)
    }
  }, [])

  useEffect(() => {
    void refresh()
    const onUnauthorized = () => setUser(null)
    window.addEventListener("cove-unauthorized", onUnauthorized)
    return () => window.removeEventListener("cove-unauthorized", onUnauthorized)
  }, [refresh])

  const loginWith = useCallback((result: AuthResponse) => {
    setToken(result.token)
    setUser(result.user)
  }, [])

  const logout = useCallback(() => {
    clearToken()
    setUser(null)
  }, [])

  const value = useMemo(
    () => ({ user, ready, loginWith, logout, refresh }),
    [user, ready, loginWith, logout, refresh],
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth() {
  const value = useContext(AuthContext)
  if (!value) throw new Error("useAuth must be used within AuthProvider")
  return value
}
