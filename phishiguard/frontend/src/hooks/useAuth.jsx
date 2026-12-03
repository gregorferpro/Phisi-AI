import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import { api, setAuthToken, setUnauthorizedHandler } from '../services/api'

const STORAGE_KEY = 'phishiguard-session'
const AuthContext = createContext(null)

function readSession() {
  try {
    const session = JSON.parse(localStorage.getItem(STORAGE_KEY) || 'null')
    if (session?.token && session.user && session.expiresAt * 1000 > Date.now()) return session
  } catch {
    /* sesión corrupta: se ignora */
  }
  localStorage.removeItem(STORAGE_KEY)
  return null
}

export function AuthProvider({ children }) {
  const [session, setSession] = useState(() => {
    const stored = readSession()
    setAuthToken(stored?.token ?? null)
    return stored
  })
  // true justo después de iniciar sesión: el layout lo usa para ofrecer vincular Gmail.
  const [justLoggedIn, setJustLoggedIn] = useState(false)

  const logout = useCallback(() => {
    localStorage.removeItem(STORAGE_KEY)
    setAuthToken(null)
    setSession(null)
  }, [])

  useEffect(() => {
    setUnauthorizedHandler(logout)
    if (!session) return undefined
    const remaining = session.expiresAt * 1000 - Date.now()
    const id = setTimeout(logout, Math.max(remaining, 0))
    return () => clearTimeout(id)
  }, [session, logout])

  const startSession = useCallback((token, expiresAt, user) => {
    const next = { token, expiresAt, user }
    localStorage.setItem(STORAGE_KEY, JSON.stringify(next))
    setAuthToken(token)
    setSession(next)
    setJustLoggedIn(true)
    return next
  }, [])

  const login = useCallback(
    async (username, password) => {
      const data = await api.login(username, password)
      return startSession(data.access_token, data.expires_at, data.user)
    },
    [startSession],
  )

  const register = useCallback(
    async (name, email, password) => {
      const data = await api.register(name, email, password)
      return startSession(data.access_token, data.expires_at, data.user)
    },
    [startSession],
  )

  /** Inicio de sesión con Google: el backend devuelve el token en el fragmento de la URL. */
  const loginWithToken = useCallback(
    async (token, expiresAt) => {
      setAuthToken(token)
      try {
        const user = await api.me()
        return startSession(token, expiresAt, user)
      } catch (error) {
        setAuthToken(null)
        throw error
      }
    },
    [startSession],
  )

  const value = useMemo(
    () => ({
      isAuthenticated: Boolean(session),
      user: session?.user ?? null,
      username: session?.user?.name ?? null,
      isAdmin: Boolean(session?.user?.is_admin),
      expiresAt: session?.expiresAt ?? null,
      login,
      register,
      loginWithToken,
      logout,
      justLoggedIn,
      clearJustLoggedIn: () => setJustLoggedIn(false),
    }),
    [session, login, register, loginWithToken, logout, justLoggedIn],
  )
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export const useAuth = () => useContext(AuthContext)
