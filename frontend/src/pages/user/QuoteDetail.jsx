import { useParams, Link, useNavigate, useLocation } from 'react-router-dom'
import { useState } from 'react'
import { api, download } from '../../api'
import { Banner, useLoad, money, StatusPill, ftime, fdate, Spinner, ErrorBox, StageProgress, Icon, RiskPill } from '../../ui'

export function Timeline({ items, final }) {
  return <ul className="timeline">{items.map((a, i) => { const last = i === items.length - 1; const bad = a.action === 'Rejected' || a.action === 'Cancelled'
    return <li key={i} className={bad ? 'bad' : last && !final ? 'now' : 'done'}><span className="mk">{bad ? '✕' : '✓'}</span><b>{a.action}</b><div className="muted small">{ftime(a.at)} · {a.actor}</div>{a.note && <div className="small">{a.note}</div>}</li> })}
    {!final && <li className="wait"><span className="mk">…</span>Waiting for decision</li>}</ul>
}

export default function QuoteDetail() {
  const { id } = useParams(); const nav = useNavigate(); const loc = useLocation()
  const { data: q, error, reload } = useLoad(() => api(`/quotes/${id}`), [id]); const [err, setErr] = useState(''); const [busy, setBusy] = useState(false)
  if (error) return <ErrorBox error={error} />
  if (!q) return <Spinner />
  const final = ['Approved', 'Rejected', 'Cancelled'].includes(q.status)
  const cancel = async () => { if (!confirm('Cancel this quotation?')) return; try { await api(`/quotes/${id}/cancel`, { method: 'POST' }); reload() } catch (e) { setErr(e.message) } }
  const pdf = async () => { setBusy(true); try { await download(`/quotes/${id}/pdf`, `Tideline-${q.ref}.pdf`) } catch (e) { setErr(e.message) } finally { setBusy(false) } }
  const pc = q.price
  return (
    <div>
      <Banner title={q.ref} sub={`${q.origin} to ${q.destination} · ${q.containers} x ${q.cargo}`} />
      {loc.state?.justSent && <div className="okmsg">Your request was sent. We will e-mail you when it is approved or rejected.</div>}
      <ErrorBox error={err} />
      <div className="row between" style={{ marginBottom: 16 }}><div className="row"><StatusPill status={q.status} />{q.valid_until && <span className="muted">Valid until {fdate(q.valid_until)}</span>}</div>
        <div className="row">
          {q.status === 'Approved' && <button className="btn primary" onClick={pdf} disabled={busy}><Icon name="download" size={18} />Download official quote (PDF)</button>}
          {['Pending', 'Under review'].includes(q.status) && <button className="btn danger" onClick={cancel}>Cancel quote</button>}
          <button className="btn" onClick={() => nav('/app/new', { state: { copy: { origin: q.origin, destination: q.destination, cargo: q.cargo, containers: q.containers, green_offset: !!q.green_offset } } })}>Quote again</button></div></div>
      {q.admin_remarks && <div className={q.status === 'Rejected' ? 'err' : 'okmsg'}><b>Message from our team:</b> {q.admin_remarks}</div>}
      <div className="grid g2" style={{ alignItems: 'start' }}>
        <div className="col">
          <div className="card"><h3>Status</h3><Timeline items={q.timeline} final={final} /></div>
          {q.status === 'Approved' && <div className="card"><h3>Shipment tracking</h3><StageProgress stage={q.tracking_stage} exception={q.exception_note} />
            <ul className="timeline" style={{ marginTop: 16 }}>{[...q.tracking].reverse().map((t, i) => <li key={i} className="done"><span className="mk">✓</span><b>{t.stage}</b><div className="muted small">{ftime(t.at)}</div>{t.note && <div className="small">{t.note}</div>}</li>)}</ul></div>}
        </div>
        <div className="col">
          <div className="card"><h3>Price</h3><table><tbody>
            <tr><td>Base freight</td><td className="num">{money(pc.per_container.base_freight_usd * q.containers, 2)}</td></tr>
            <tr><td>Fuel surcharge</td><td className="num">{money(pc.per_container.fuel_surcharge_usd * q.containers, 2)}</td></tr>
            <tr><td>Port charges</td><td className="num">{money(pc.per_container.port_charge_usd * q.containers, 2)}</td></tr>
            <tr><td>Risk surcharge</td><td className="num">{money(pc.per_container.risk_surcharge_usd * q.containers, 2)}</td></tr>
            <tr><td>Service fee and demand adjustment</td><td className="num">{money(pc.freight_total_usd - (pc.per_container.base_freight_usd + pc.per_container.fuel_surcharge_usd + pc.per_container.port_charge_usd + pc.per_container.risk_surcharge_usd) * q.containers, 2)}</td></tr>
            {pc.offset_usd > 0 && <tr><td>Green Offset</td><td className="num">{money(pc.offset_usd, 2)}</td></tr>}
            <tr><td><b>Total</b></td><td className="num"><b>{money(q.total_usd, 2)}</b></td></tr></tbody></table></div>
          <div className="card"><h3>Route and carbon</h3><dl className="kv"><dt>Route</dt><dd>{q.route.route_id}</dd><dt>Transit</dt><dd>{q.route.transit_days} days</dd><dt>Distance</dt><dd>{q.route.distance_nm.toLocaleString()} nm</dd><dt>Stops</dt><dd>{q.route.stops}{q.route.hubs.length ? ': ' + q.route.hubs.map((h) => h.name).join(', ') : ''}</dd><dt>Risk</dt><dd><RiskPill level={q.route.risk_level} /></dd><dt>CO2</dt><dd>{q.co2_t} t {q.offset_usd > 0 ? '(offset included)' : ''}</dd></dl></div>
          {q.notes && <div className="card"><h3>Your notes</h3><p>{q.notes}</p></div>}
        </div>
      </div>
    </div>)
}
