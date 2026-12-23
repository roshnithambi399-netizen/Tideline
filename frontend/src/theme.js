import { useState, useEffect } from 'react'
export function useTheme() {
  const [theme, setTheme] = useState(() => document.documentElement.dataset.theme || 'dark')
  useEffect(() => { document.documentElement.dataset.theme = theme; try { localStorage.setItem('tl-theme', theme) } catch {} }, [theme])
  return [theme, () => setTheme((t) => (t === 'dark' ? 'light' : 'dark'))]
}
