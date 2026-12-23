const TOKEN_KEY = 'tl-token'
export const getToken = () => localStorage.getItem(TOKEN_KEY)
export const setToken = (t) => (t ? localStorage.setItem(TOKEN_KEY, t) : localStorage.removeItem(TOKEN_KEY))

export async function api(path, { method = 'GET', body, blob } = {}) {
  const headers = {}
  const t = getToken()
  if (t) headers.Authorization = `Bearer ${t}`
  if (body !== undefined) headers['Content-Type'] = 'application/json'
  let res
  try {
    res = await fetch(`/api${path}`, { method, headers, body: body !== undefined ? JSON.stringify(body) : undefined })
  } catch {
    throw new Error('Cannot reach the Tideline server. Is the backend running on port 8000?')
  }
  if (res.status === 401 && t && !path.startsWith('/auth/login') && !path.startsWith('/auth/signup')) {
    setToken(null); window.dispatchEvent(new Event('tl-logout'))
  }
  if (!res.ok) {
    let msg = `Something went wrong (${res.status}).`
    try { const d = await res.json(); msg = typeof d.detail === 'string' ? d.detail : Array.isArray(d.detail) ? 'Please check the details you entered.' : msg } catch {}
    const err = new Error(msg); err.status = res.status; throw err
  }
  if (blob) return res.blob()
  return res.json()
}

export async function download(path, filename) {
  const b = await api(path, { blob: true })
  const url = URL.createObjectURL(b)
  const a = document.createElement('a'); a.href = url; a.download = filename; document.body.appendChild(a); a.click(); a.remove()
  setTimeout(() => URL.revokeObjectURL(url), 2000)
}
