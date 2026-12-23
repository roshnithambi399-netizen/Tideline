import { Link, useSearchParams } from 'react-router-dom'
import { useState } from 'react'
import { api, download } from '../../api'
import { Banner, useLoad, money, StatusPill, fdate, Spinner, ErrorBox, Icon } from '../../ui'

export default function Requests() {
  const [sp, setSp] = useSearchParams(); const [q, setQ] = useState(''); const [df, setDf] = useState(''); const [dt, setDt] = useState(''); const status = sp.get('status') || ''
  const qs = new URLSearchParams({ q, status, date_from: df, date_to: dt }).toString()
  const { data, error } = useLoad(() => api(`/admin/quotes?${qs}`), [qs])
  return (<div><Banner title="Requests" sub="Open a request to review, adjust the price and decide." /><ErrorBox error={error} />
    <div className="card row" style={{ marginBottom: 16, alignItems: 'flex-end' }}>
      <div className="field grow" style={{ margin: 0 }}><label htmlFor="s">Search</label><input id="s" placeholder="E-mail, reference, port..." value={q} onChange={(e) => setQ(e.target.value)} /></div>
      <div className="field" style={{ margin: 0 }}><label htmlFor="st">Status</label><select id="st" value={status} onChange={(e) => setSp(e.target.value ? { status: e.target.value } : {})}><option value="">All</option>{['Pending', 'Under review', 'Approved', 'Rejected', 'Cancelled'].map((s) => <option key={s}>{s}</option>)}</select></div>
      <div className="field" style={{ margin: 0 }}><label htmlFor="f">From date</label><input id="f" type="date" value={df} onChange={(e) => setDf(e.target.value)} /></div>
      <div className="field" style={{ margin: 0 }}><label htmlFor="t">To date</label><input id="t" type="date" value={dt} onChange={(e) => setDt(e.target.value)} /></div>
      <button className="btn" onClick={() => download(`/admin/quotes/export.csv?status=${encodeURIComponent(status)}`, 'tideline-quotations.csv')}><Icon name="download" size={18} />Export CSV</button></div>
    {!data ? <Spinner /> : data.length === 0 ? <div className="card empty">No requests match.</div> :
      <div className="tablewrap"><table><thead><tr><th>Reference</th><th>Customer</th><th>Trip</th><th>Cargo</th><th>Status</th><th className="num">Total</th><th className="num">Profit</th><th>Date</th></tr></thead><tbody>
        {data.map((r) => <tr key={r.id}><td><Link to={`/admin/requests/${r.id}`}><b>{r.ref}</b></Link></td><td>{r.user_email}</td><td>{r.origin} to {r.destination}<div className="muted small">{r.route_id}</div></td><td>{r.containers} x {r.cargo}</td><td><StatusPill status={r.status} /></td><td className="num">{money(r.total_usd)}</td><td className="num">{money(r.profit_usd)}</td><td>{fdate(r.created_at)}</td></tr>)}</tbody></table></div>}
  </div>)
}
