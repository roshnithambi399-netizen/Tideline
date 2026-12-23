import { useParams } from 'react-router-dom'
import { useState, useEffect } from 'react'
import { api } from '../../api'
import { Banner, useLoad, money, StatusPill, Spinner, ErrorBox, ftime, RiskPill, CustomsPill, StageProgress, Tip, fdate } from '../../ui'
import { Timeline } from '../user/QuoteDetail'

const OK = ['Approved. Thank you for choosing Tideline.', 'Approved. Please send the remaining documents before loading.', 'Approved at the quoted price, valid for 7 days.']
const NO = ['Rejected: the cargo is restricted on this route.', 'Rejected: required documents are missing. Please resubmit.', 'Rejected: price no longer available. Please request a new quote.']

export default function RequestDetail() {
  const { id } = useParams(); const { data: q, error, reload } = useLoad(() => api(`/admin/quotes/${id}`), [id]); const [m, setM] = useState({ margin: '', fuel: 0, risk: 0 }); const [sim, setSim] = useState(null)
  const [remarks, setRemarks] = useState(''); const [err, setErr] = useState(''); const [note, setNote] = useState(''); const [stage, setStage] = useState(''); const [exc, setExc] = useState(''); const [msg, setMsg] = useState('')
  useEffect(() => { if (q) setM({ margin: q.price.margin_percent, fuel: q.fuel_extra_percent || 0, risk: q.risk_extra_usd || 0 }) }, [q?.id, q?.total_usd])
  const body = () => ({ margin_percent: Number(m.margin), fuel_extra_percent: Number(m.fuel), risk_extra_usd: Number(m.risk) })
  useEffect(() => { if (!q || m.margin === '' || !['Pending', 'Under review'].includes(q.status)) return; const t = setTimeout(() => api(`/admin/quotes/${id}/simulate`, { method: 'POST', body: body() }).then(setSim).catch(() => {}), 250); return () => clearTimeout(t) }, [m.margin, m.fuel, m.risk, q?.id])
  const act = async (fn, ok) => { setErr(''); setMsg(''); try { const r = await fn(); setMsg(typeof r === 'string' ? r : ok); reload() } catch (e) { setErr(e.message) } }
  if (error) return <ErrorBox error={error} />
  if (!q) return <Spinner />
  const open = ['Pending', 'Under review'].includes(q.status); const c = q.customer || {}; const dk = q.docs || {}
  return (<div><Banner title={q.ref} sub={`${q.user_email} · ${q.origin} to ${q.destination} · ${q.containers} x ${q.cargo}`} />
    <div className="row" style={{ marginBottom: 14 }}><StatusPill status={q.status} />{q.decided_by && <span className="muted small">by {q.decided_by} on {ftime(q.decided_at)}</span>}</div>
    <ErrorBox error={err} />{msg && <div className="okmsg">{msg}</div>}
    <div className="grid g2" style={{ alignItems: 'start' }}>
      <div className="col">
        <div className="card"><h3>Customer and shipment</h3><dl className="kv"><dt>Customer</dt><dd>{c.name || '-'} · {c.company || '-'}</dd><dt>Phone</dt><dd>{c.phone || '-'}</dd><dt>Route</dt><dd>{q.route_id}: {q.route.transit_days} days, {q.route.distance_nm.toLocaleString()} nm, {q.route.stops} stop(s)</dd><dt>Risk</dt><dd><RiskPill level={q.route.risk_level} /> <CustomsPill status={q.route.customs.status} /></dd>
          <dt>Documents</dt><dd>{['commercial_invoice', 'packing_list', 'certificate_of_origin'].map((k) => `${k.replace(/_/g, ' ')}: ${dk[k] ? 'yes' : 'no'}`).join(' · ')} · HS code: {typeof dk.hs_code === 'string' ? dk.hs_code : dk.hs_code ? 'yes' : 'no'}</dd>{q.notes && <><dt>Notes</dt><dd>{q.notes}</dd></>}</dl></div>
        <div className="card"><h3>Money</h3><table><tbody><tr><td>Our cost</td><td className="num">{money(q.cost_usd, 2)}</td></tr><tr><td>Our profit <span className="muted small">({q.price.margin_percent}% of price)</span></td><td className="num">{money(q.profit_usd, 2)}</td></tr>{q.offset_usd > 0 && <tr><td>Green Offset</td><td className="num">{money(q.offset_usd, 2)}</td></tr>}<tr><td><b>Customer price</b></td><td className="num"><b>{money(q.total_usd, 2)}</b></td></tr><tr><td>CO2</td><td className="num">{q.co2_t} t</td></tr></tbody></table></div>
        {open && <details><summary>Price simulator: change our profit and see the effect <Tip text="Drag the sliders. Nothing is saved until you press Apply. The customer sees the new price." /></summary>
          <div className="field"><label>Our profit margin: <b>{m.margin}%</b></label><div className="range"><input type="range" min="0" max="40" step="0.5" value={m.margin} onChange={(e) => setM({ ...m, margin: e.target.value })} /></div></div>
          <div className="grid g2"><div className="field"><label>Extra fuel surcharge: {m.fuel}%</label><input type="range" min="-20" max="50" value={m.fuel} onChange={(e) => setM({ ...m, fuel: e.target.value })} /></div><div className="field"><label>Extra risk charge per container ($)</label><input type="number" min="0" value={m.risk} onChange={(e) => setM({ ...m, risk: e.target.value })} /></div></div>
          {sim && <div className="infobox"><div>Price: {money(sim.old.total_usd)} to <b>{money(sim.new.total_usd)}</b> ({sim.price_change_usd >= 0 ? '+' : ''}{money(sim.price_change_usd)})</div><div>Our profit: {money(sim.old.profit_usd)} to <b>{money(sim.new.profit_usd)}</b> ({sim.profit_change_usd >= 0 ? '+' : ''}{money(sim.profit_change_usd)})</div></div>}
          <button className="btn primary" style={{ marginTop: 12 }} onClick={() => act(() => api(`/admin/quotes/${id}/adjust`, { method: 'POST', body: body() }), 'New price applied.')}>Apply this price</button></details>}
      </div>
      <div className="col">
        {open && <div className="card"><h3>Decision</h3>
          <div className="field"><label htmlFor="rm">Message to the customer</label><textarea id="rm" rows={3} value={remarks} onChange={(e) => setRemarks(e.target.value)} placeholder="Choose a ready-made message below or write your own." />
            <div className="row" style={{ marginTop: 6 }}>{[...OK, ...NO].map((t) => <button key={t} type="button" className="chip" onClick={() => setRemarks(t)}>{t.length > 38 ? t.slice(0, 36) + '...' : t}</button>)}</div></div>
          <div className="row"><button className="btn primary grow" onClick={() => act(async () => { const r = await api(`/admin/quotes/${id}/decision`, { method: 'POST', body: { decision: 'Approved', remarks } }); return r.email_status === 'sent' ? 'Approved. The customer was e-mailed.' : 'Approved, but the e-mail was ' + r.email_status }, '')}>Approve</button>
            <button className="btn danger grow" onClick={() => act(async () => { const r = await api(`/admin/quotes/${id}/decision`, { method: 'POST', body: { decision: 'Rejected', remarks } }); return r.email_status === 'sent' ? 'Rejected. The customer was e-mailed.' : 'Rejected, but the e-mail was ' + r.email_status }, '')}>Reject</button></div></div>}
        {q.status === 'Approved' && <div className="card"><h3>Shipment tracking</h3><StageProgress stage={q.tracking_stage} exception={q.exception_note} />
          <div className="field" style={{ marginTop: 14 }}><label htmlFor="sg">Move to stage</label><select id="sg" value={stage} onChange={(e) => setStage(e.target.value)}><option value="">Choose...</option>{q.stages.map((s) => <option key={s}>{s}</option>)}</select></div>
          <div className="field"><label htmlFor="nt">Note (optional)</label><input id="nt" value={note} onChange={(e) => setNote(e.target.value)} /></div>
          <div className="row"><button className="btn primary" disabled={!stage} onClick={() => act(() => api(`/admin/quotes/${id}/tracking`, { method: 'POST', body: { stage, note } }), 'Stage updated.').then(() => { setStage(''); setNote('') })}>Update stage</button>
            <input style={{ flex: 1, minWidth: 140 }} placeholder="Report a problem..." value={exc} onChange={(e) => setExc(e.target.value)} aria-label="Exception note" /><button className="btn" disabled={!exc} onClick={() => act(() => api(`/admin/quotes/${id}/tracking`, { method: 'POST', body: { exception: true, note: exc } }), 'Exception reported.').then(() => setExc(''))}>Report exception</button></div></div>}
        <details><summary>Activity history ({q.audit.length})</summary><Timeline items={q.audit} final /></details>
      </div></div></div>)
}
