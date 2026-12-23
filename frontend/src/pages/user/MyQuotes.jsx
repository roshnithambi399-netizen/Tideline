import { Link } from 'react-router-dom'
import { useState } from 'react'
import { api } from '../../api'
import { Banner, useLoad, money, StatusPill, fdate, Spinner, ErrorBox } from '../../ui'

export default function MyQuotes() {
  const { data, error } = useLoad(() => api('/quotes')); const [f, setF] = useState('')
  const rows = (data || []).filter((r) => !f || r.status === f)
  return (<div><Banner title="My quotes" sub="Follow every request from submitted to approved." />
    <ErrorBox error={error} />
    <div className="row" style={{ marginBottom: 14 }}>{['', 'Pending', 'Under review', 'Approved', 'Rejected', 'Cancelled'].map((s) => <button key={s} className={`btn sm ${f === s ? 'primary' : ''}`} onClick={() => setF(s)}>{s || 'All'}</button>)}<span className="grow" /><Link to="/app/new" className="btn primary">New quote</Link></div>
    {!data ? <Spinner /> : rows.length === 0 ? <div className="card empty">Nothing here yet.</div> :
      <div className="tablewrap"><table><thead><tr><th>Reference</th><th>Trip</th><th>Cargo</th><th>Route</th><th>Status</th><th className="num">Total</th><th>Date</th></tr></thead><tbody>
        {rows.map((r) => <tr key={r.id}><td><Link to={`/app/quotes/${r.id}`}><b>{r.ref}</b></Link></td><td>{r.origin} to {r.destination}</td><td>{r.containers} x {r.cargo}</td><td>{r.route_id}</td><td><StatusPill status={r.status} /></td><td className="num">{money(r.total_usd)}</td><td>{fdate(r.created_at)}</td></tr>)}</tbody></table></div>}
  </div>)
}
