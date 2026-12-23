import { useState } from 'react'
import { api } from '../../api'
import { Banner, useLoad, Spinner, ErrorBox, money, Icon } from '../../ui'

const BLANK = { origin: '', destination: '', route_type: 'Alternative', distance_nm: '', transit_days: '', transshipments: 1, base_freight_usd: '', fuel_surcharge_usd: 75, port_charge_usd: 75, risk_surcharge_usd: 50, demand_factor: 1 }
const NUM = ['distance_nm', 'transit_days', 'transshipments', 'base_freight_usd', 'fuel_surcharge_usd', 'port_charge_usd', 'risk_surcharge_usd', 'demand_factor']

function RouteForm({ ports, initial, editing, onDone, onCancel }) {
  const [f, setF] = useState(initial); const [err, setErr] = useState(''); const [busy, setBusy] = useState(false)
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value })
  const save = async (e) => {
    e.preventDefault(); setErr(''); setBusy(true)
    const body = { ...f }; NUM.forEach((k) => { body[k] = Number(body[k]) })
    try { const r = await api(editing ? `/admin/routes/${editing}` : '/admin/routes', { method: editing ? 'PUT' : 'POST', body }); onDone(editing ? `${editing} saved.` : `Route ${r.route_id} added.`) } catch (x) { setErr(x.message) } finally { setBusy(false) }
  }
  const F = ({ k, label, type = 'number', step, hint }) => <div className="field"><label htmlFor={`rf-${k}`}>{label}</label><input id={`rf-${k}`} type={type} step={step} required value={f[k]} onChange={set(k)} />{hint && <div className="hint">{hint}</div>}</div>
  return (
    <form className="card routeform" onSubmit={save}>
      <div className="row between"><div><div className="eyebrow">{editing ? 'Edit route' : 'New route'}</div><h3 style={{ margin: 0 }}>{editing ? `${editing}: ${initial.origin} to ${initial.destination}` : 'Add a route'}</h3></div><button type="button" className="btn sm ghost" onClick={onCancel}>Close</button></div>
      <ErrorBox error={err} />
      <div className="formgrid">
        {!editing && <><div className="field"><label htmlFor="rf-o">Origin port</label><select id="rf-o" required value={f.origin} onChange={set('origin')}><option value="">Choose...</option>{ports.map((p) => <option key={p}>{p}</option>)}</select></div>
          <div className="field"><label htmlFor="rf-d">Destination port</label><select id="rf-d" required value={f.destination} onChange={set('destination')}><option value="">Choose...</option>{ports.filter((p) => p !== f.origin).map((p) => <option key={p}>{p}</option>)}</select></div></>}
        <div className="field"><label htmlFor="rf-t">Route type</label><select id="rf-t" value={f.route_type} onChange={set('route_type')}><option>Standard</option><option>Alternative</option></select></div>
        <F k="distance_nm" label="Distance (nautical miles)" /><F k="transit_days" label="Transit time (days)" /><F k="transshipments" label="Stops (transshipments)" hint="0 to 6" />
        <F k="base_freight_usd" label="Base freight ($ per container)" /><F k="fuel_surcharge_usd" label="Fuel surcharge ($)" /><F k="port_charge_usd" label="Port charges ($)" /><F k="risk_surcharge_usd" label="Risk surcharge ($)" /><F k="demand_factor" label="Demand factor" step="0.05" hint="1.0 is normal. 1.2 means 20% higher demand." />
      </div>
      {!editing && <p className="muted small">Weather and customs rules are copied from another route on the same ports (or the first route), so the new route works in quotes straight away. Edit them in the CSV files for fine tuning.</p>}
      <div className="row"><button className="btn primary" disabled={busy}>{busy ? 'Saving...' : editing ? 'Save changes' : 'Add route'}</button><button type="button" className="btn ghost" onClick={onCancel}>Cancel</button></div>
    </form>)
}

export default function RoutesAdmin() {
  const [q, setQ] = useState({ search: '', origin: '', destination: '', status: '', page: 1 }); const [panel, setPanel] = useState(null); const [msg, setMsg] = useState(''); const [err, setErr] = useState('')
  const qs = new URLSearchParams(Object.entries(q).filter(([, v]) => v !== '' && v !== null)).toString()
  const { data, error, reload } = useLoad(() => api(`/admin/routes?${qs}`), [qs])
  const setF = (k) => (e) => setQ({ ...q, [k]: e.target.value, page: 1 })
  const toggle = async (r) => { setErr(''); setMsg(''); try { const x = await api(`/admin/routes/${r.route_id}/toggle`, { method: 'POST' }); setMsg(`${r.route_id} is now ${x.active ? 'ON: customers can choose it.' : 'OFF: hidden from new quotes.'}`); reload() } catch (e) { setErr(e.message) } }
  if (error) return <ErrorBox error={error} />
  if (!data) return <Spinner />
  return (
    <div>
      <Banner eyebrow="Route network" title="Routes" sub="Add, edit and switch routes on or off. Changes apply to new quotes straight away." />
      <ErrorBox error={err} />{msg && <div className="okmsg" role="status">{msg}</div>}
      <div className="grid g4" style={{ marginBottom: 18 }}>
        <div className="card stat"><span className="l">All routes</span><span className="v">{data.active_total + data.off_total}</span></div>
        <div className="card stat"><span className="l">Switched on</span><span className="v">{data.active_total}</span></div>
        <div className="card stat"><span className="l">Switched off</span><span className="v">{data.off_total}</span></div>
        <button className="card stat addcard" onClick={() => setPanel({ mode: 'add' })}><span className="l">New route</span><span className="v"><Icon name="plus" size={30} /></span></button>
      </div>
      {panel && <RouteForm key={panel.route?.route_id || 'new'} ports={data.ports} editing={panel.route?.route_id} initial={panel.route ? Object.fromEntries(Object.entries(panel.route).map(([k, v]) => [k, v ?? ''])) : BLANK}
        onDone={(m) => { setPanel(null); setMsg(m); reload() }} onCancel={() => setPanel(null)} />}
      <div className="card">
        <div className="filters">
          <div className="field grow" style={{ margin: 0 }}><label htmlFor="rs">Search</label><input id="rs" value={q.search} onChange={setF('search')} placeholder="Route ID or port" /></div>
          <div className="field" style={{ margin: 0 }}><label htmlFor="ro">Origin</label><select id="ro" value={q.origin} onChange={setF('origin')}><option value="">All</option>{data.origins.map((p) => <option key={p}>{p}</option>)}</select></div>
          <div className="field" style={{ margin: 0 }}><label htmlFor="rd">Destination</label><select id="rd" value={q.destination} onChange={setF('destination')}><option value="">All</option>{data.destinations.map((p) => <option key={p}>{p}</option>)}</select></div>
          <div className="field" style={{ margin: 0 }}><label htmlFor="rst">Status</label><select id="rst" value={q.status} onChange={setF('status')}><option value="">All</option><option value="active">On</option><option value="off">Off</option></select></div>
        </div>
        <div className="tablewrap" style={{ marginTop: 14 }}><table><thead><tr><th>Route</th><th>From to</th><th>Type</th><th className="num">Distance (nm)</th><th className="num">Days</th><th className="num">Stops</th><th className="num">Base freight</th><th className="num">Quotes</th><th>Status</th><th></th></tr></thead>
          <tbody>{data.routes.length === 0 ? <tr><td colSpan={10} className="empty">No routes match.</td></tr> : data.routes.map((r) => (
            <tr key={r.route_id} style={{ opacity: r.active ? 1 : 0.6 }}><td><b>{r.route_id}</b></td><td>{r.origin} to {r.destination}</td><td>{r.route_type}</td><td className="num">{r.distance_nm.toLocaleString()}</td><td className="num">{r.transit_days}</td><td className="num">{r.transshipments}</td><td className="num">{money(r.base_freight_usd)}</td><td className="num">{r.quotes}</td>
              <td><span className={`pill ${r.active ? 'ok' : 'bad'}`}>{r.active ? 'On' : 'Off'}</span></td>
              <td style={{ whiteSpace: 'nowrap' }}><button className="btn sm ghost" onClick={() => { setPanel({ mode: 'edit', route: r }); window.scrollTo({ top: 0, behavior: 'smooth' }) }}><Icon name="edit" size={14} /> Edit</button> <button className="btn sm ghost" onClick={() => toggle(r)}>{r.active ? 'Switch off' : 'Switch on'}</button></td></tr>))}</tbody></table></div>
        <div className="row between" style={{ marginTop: 12 }}><span className="muted small">{data.total} route{data.total === 1 ? '' : 's'} · page {data.page} of {data.pages}</span>
          <span><button className="btn sm ghost" disabled={data.page <= 1} onClick={() => setQ({ ...q, page: q.page - 1 })}>Previous</button> <button className="btn sm ghost" disabled={data.page >= data.pages} onClick={() => setQ({ ...q, page: q.page + 1 })}>Next</button></span></div>
      </div>
    </div>)
}
