import { createContext, useContext, useEffect, useState, useCallback } from 'react'
import { api, getToken, setToken } from './api'

const Ctx = createContext(null)
export const useAuth = () => useContext(Ctx)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [ready, setReady] = useState(false)
  const logout = useCallback(() => { setToken(null); setUser(null) }, [])
  useEffect(() => {
    const h = () => setUser(null)
    window.addEventListener('tl-logout', h)
    if (getToken()) api('/auth/me').then(setUser).catch(() => setToken(null)).finally(() => setReady(true))
    else setReady(true)
    return () => window.removeEventListener('tl-logout', h)
  }, [])
  const signIn = (token, u) => { setToken(token); setUser(u) }
  return <Ctx.Provider value={{ user, setUser, ready, signIn, logout }}>{children}</Ctx.Provider>
}
