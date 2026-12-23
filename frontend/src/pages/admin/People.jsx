import { useState } from 'react'
import { api } from '../../api'
import { useAuth } from '../../auth'
import { Banner, useLoad, Spinner, ErrorBox, fdate, ftime } from '../../ui'

export default function People() {
  const { user } = useAuth(); const { data, error, reload } = useLoad(() => api('/admin/users')); const [e, setE] = useState(''); const [email, setEmail] = useState(''); const [m, setM] = useState(''); const [err, setErr] = useState(''); const [busy, setBusy] = useState(false)
  const add = async () => { setErr(''); setM(''); setBusy(true); try { const r = await api('/admin/admins', { method: 'POST', body: { email, name: e } }); setM(r.message); setEmail(''); setE(''); reload() } catch (x) { setErr(x.message) } finally { setBusy(false) } }
  const toggle = async (id) => { setErr(''); try { await api(`/admin/users/${id}/toggle`, { method: 'POST' }); reload() } catch (x) { setErr(x.message) } }
  if (error) return <ErrorBox error={error} />
  if (!data) return <Spinner />
  const Table = ({ rows, admin }) => <div className="tablewrap"><table><thead><tr><th>Name / company</th><th>E-mail</th><th>Phone</th><th>Quotes</th><th>Last sign-in</th><th></th></tr></thead><tbody>{rows.map((u) => <tr key={u.id}><td><b>{u.name || '-'}</b><div className="muted small">{u.company}</div></td><td>{u.email}{u.is_main_admin ? <span className="badge"> main admin</span> : ''}</td><td>{u.phone || '-'}</td><td>{u.quotes}</td><td>{u.last_login ? ftime(u.last_login) : 'Never'}</td><td>{!u.is_main_admin && (!admin || user.is_main_admin) && <button className="btn sm" onClick={() => toggle(u.id)}>{u.active ? 'Switch off' : 'Switch on'}</button>}{!u.active && <span className="pill gray">Off</span>}</td></tr>)}</tbody></table></div>
  return (<div><Banner title="People" sub="Customers and admins." /><ErrorBox error={err} />{m && <div className="okmsg">{m}</div>}
    {user.is_main_admin && data.some((u) => u.role === 'admin' && u.approved === 0 && u.verified) && <div className="card" style={{ marginBottom: 18, borderColor: 'var(--warn)' }}><div className="eyebrow">Needs your decision</div><h3>Admin access requests</h3>
      <div className="tablewrap"><table><thead><tr><th>Name</th><th>E-mail</th><th>Phone</th><th>Requested</th><th></th></tr></thead><tbody>{data.filter((u) => u.role === 'admin' && u.approved === 0 && u.verified).map((u) => <tr key={u.id}><td><b>{u.name || '-'}</b></td><td>{u.email}</td><td>{u.phone || '-'}</td><td>{fdate(u.created_at)}</td>
        <td style={{ whiteSpace: 'nowrap' }}><button className="btn sm primary" onClick={async () => { setErr(''); try { await api(`/admin/admins/${u.id}/approve`, { method: 'POST' }); reload() } catch (x) { setErr(x.message) } }}>Approve</button> <button className="btn sm ghost" onClick={async () => { if (!window.confirm('Reject this request?')) return; setErr(''); try { await api(`/admin/admins/${u.id}/reject`, { method: 'POST' }); reload() } catch (x) { setErr(x.message) } }}>Reject</button></td></tr>)}</tbody></table></div></div>}
    <div className="card" style={{ marginBottom: 18 }}><h3>Admins</h3><Table rows={data.filter((u) => u.role === 'admin' && u.approved !== 0)} admin />
      {user.is_main_admin ? <div className="row" style={{ marginTop: 14, alignItems: 'flex-end' }}><div className="field grow" style={{ margin: 0 }}><label htmlFor="ae">New admin e-mail</label><input id="ae" type="email" value={email} onChange={(x) => setEmail(x.target.value)} /></div><div className="field" style={{ margin: 0 }}><label htmlFor="an">Name (optional)</label><input id="an" value={e} onChange={(x) => setE(x.target.value)} /></div><button className="btn primary" disabled={!email || busy} onClick={add}>{busy ? 'Sending...' : 'Add admin'}</button></div> : <p className="muted small">Only the main admin can add admins.</p>}
      <p className="muted small">The new admin gets an e-mail with a temporary password and signs in with an e-mail code.</p></div>
    <div className="card"><h3>Customers ({data.filter((u) => u.role === 'user').length})</h3><Table rows={data.filter((u) => u.role === 'user')} /></div></div>)
}
