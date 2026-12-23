import { useState } from 'react'
import { api } from '../../api'
import { useAuth } from '../../auth'
import { Banner, ErrorBox } from '../../ui'
import PhoneInput, { phoneError } from '../../components/PhoneInput'

export default function Profile() {
  const { user, setUser } = useAuth(); const [f, setF] = useState({ name: user.name || '', company: user.company || '', phone: user.phone || '' }); const [p, setP] = useState({ current_password: '', new_password: '' }); const [m, setM] = useState(''); const [e, setE] = useState('')
  const run = async (fn, ok) => { setE(''); setM(''); try { await fn(); setM(ok) } catch (x) { setE(x.message) } }
  return (<div><Banner title="My profile" /><ErrorBox error={e} />{m && <div className="okmsg">{m}</div>}
    <div className="grid g2" style={{ alignItems: 'start' }}>
      <div className="card"><h3>Details</h3><div className="field"><label>E-mail</label><input value={user.email} disabled /></div>
        {['name', 'company'].map((k) => <div className="field" key={k}><label htmlFor={k}>{k[0].toUpperCase() + k.slice(1)}</label><input id={k} value={f[k]} onChange={(x) => setF({ ...f, [k]: x.target.value })} /></div>)}
        <div className="field"><label htmlFor="ph">Phone</label><PhoneInput id="ph" value={f.phone} onChange={(v) => setF({ ...f, phone: v })} invalid={!!f.phone && !!phoneError(f.phone)} />{f.phone && phoneError(f.phone) && <div className="ferr" role="alert">{phoneError(f.phone)}</div>}</div>
        <button className="btn primary" onClick={() => run(async () => { if (f.phone && phoneError(f.phone)) throw new Error(phoneError(f.phone)); setUser(await api('/auth/profile', { method: 'PUT', body: f })) }, 'Profile saved.')}>Save</button></div>
      <div className="card"><h3>Change password</h3>
        <div className="field"><label htmlFor="cp">Current password</label><input id="cp" type="password" value={p.current_password} onChange={(x) => setP({ ...p, current_password: x.target.value })} /></div>
        <div className="field"><label htmlFor="np">New password</label><input id="np" type="password" value={p.new_password} onChange={(x) => setP({ ...p, new_password: x.target.value })} /><div className="hint">At least 8 characters with letters and numbers.</div></div>
        <button className="btn primary" onClick={() => run(async () => { await api('/auth/change-password', { method: 'POST', body: p }); setP({ current_password: '', new_password: '' }) }, 'Password changed.')}>Change password</button></div></div></div>)
}
