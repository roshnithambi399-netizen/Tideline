import { useEffect, useMemo, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { api } from '../../api'
import { useAuth } from '../../auth'
import { useLoad, money, StatusPill, fdate, Spinner } from '../../ui'

export default function UserHome() {
  const { user } = useAuth(); const nav = useNavigate()
  const s = useLoad(() => api('/summary')); const q = useLoad(() => api('/quotes'))
  const [meta, setMeta] = useState(null); const [trip, setTrip] = useState({ origin: '', destination: '', cargo: 'General Cargo', containers: 1, green_offset: false })
  useEffect(() => { api('/meta').then((m) => { setMeta(m); setTrip((t) => ({ ...t, cargo: m.cargos.includes(t.cargo) ? t.cargo : '' })) }).catch(() => {}) }, [])
  const dests = useMemo(() => (meta && trip.origin ? meta.pairs[trip.origin] || [] : []), [meta, trip.origin])
  const ok = trip.origin && trip.destination && trip.cargo && Number(trip.containers) >= 1 && Number(trip.containers) <= 500
  const first = user.name ? user.name.split(' ')[0] : ''
  const analyse = (e) => { e.preventDefault(); if (ok) nav('/app/new', { state: { prefill: { ...trip, containers: Number(trip.containers) }, autorun: true } }) }
  return (
    <div>
      <section className="herocard">
        <div className="eyebrow" style={{ color: '#5eead4' }}>Customer portal</div>
        <h1>Good to see you{first ? `, ${first}` : ''}.</h1>
        <p>Plan a voyage, understand the risks, see the carbon footprint and request a digital quotation.</p>
      </section>

      <form className="card studio" onSubmit={analyse}>
        <div className="head"><div><div className="eyebrow">Route intelligence</div><h3>Build a shipment</h3></div><span className="aipill">AI-ANALYSED</span></div>
        <div className="fields">
          <div><label htmlFor="ho">Origin</label><select id="ho" value={trip.origin} onChange={(e) => setTrip({ ...trip, origin: e.target.value, destination: '' })}><option value="">Select port</option>{meta?.origins.map((o) => <option key={o}>{o}</option>)}</select></div>
          <div><label htmlFor="hd">Destination</label><select id="hd" value={trip.destination} disabled={!trip.origin} onChange={(e) => setTrip({ ...trip, destination: e.target.value })}><option value="">{trip.origin ? 'Select port' : 'Pick origin first'}</option>{dests.map((o) => <option key={o}>{o}</option>)}</select></div>
          <div><label htmlFor="hc">Cargo</label><select id="hc" value={trip.cargo} onChange={(e) => setTrip({ ...trip, cargo: e.target.value })}><option value="">Select cargo</option>{meta?.cargos.map((o) => <option key={o}>{o}</option>)}</select></div>
          <div><label htmlFor="hn">Containers</label><input id="hn" type="number" min="1" max="500" value={trip.containers} onChange={(e) => setTrip({ ...trip, containers: e.target.value })} /></div>
          <button className="btn primary lg" disabled={!ok}>Analyse voyage →</button>
        </div>
      </form>

      {s.data && <div className="grid g4" style={{ marginBottom: 22 }}>
        <Link to="/app/quotes" className="card stat"><span className="l">Total quotations</span><span className="v">{s.data.total}</span></Link>
        <Link to="/app/quotes" className="card stat"><span className="l">Waiting for review</span><span className="v">{s.data.pending}</span></Link>
        <Link to="/app/quotes" className="card stat"><span className="l">Approved</span><span className="v">{s.data.approved}</span><span className="muted small">{money(s.data.approved_value_usd)}</span></Link>
        <div className="card stat"><span className="l">Estimated CO₂e</span><span className="v">{s.data.co2_t} t</span><span className="muted small">Approved shipments</span></div></div>}
      <div className="card"><div className="eyebrow">History</div><h3>Recent quotes</h3>
        {!q.data ? <Spinner /> : q.data.length === 0 ? <div className="empty">No quotes yet. Build a shipment above to make your first one.</div> :
          <div className="tablewrap"><table><thead><tr><th>Reference</th><th>Trip</th><th>Status</th><th className="num">Total</th><th>Date</th></tr></thead><tbody>
            {q.data.slice(0, 5).map((r) => <tr key={r.id}><td><Link to={`/app/quotes/${r.id}`}>{r.ref}</Link></td><td>{r.origin} to {r.destination}</td><td><StatusPill status={r.status} /></td><td className="num">{money(r.total_usd)}</td><td>{fdate(r.created_at)}</td></tr>)}</tbody></table></div>}
      </div>
    </div>)
}
