import { useState, useEffect } from 'react'
import { api } from '../../api'
import { Banner, RiskPill, ErrorBox, Spinner } from '../../ui'

export default function Weather() {
  const [meta, setMeta] = useState(null); const [o, setO] = useState(''); const [d, setD] = useState(''); const [rows, setRows] = useState(null); const [err, setErr] = useState('')
  useEffect(() => { api('/meta').then(setMeta) }, [])
  const check = async () => { setErr(''); setRows(null); try { setRows(await api(`/weather?origin=${encodeURIComponent(o)}&destination=${encodeURIComponent(d)}`)) } catch (e) { setErr(e.message) } }
  if (!meta) return <Spinner />
  return (<div><Banner title="Weather check" sub="Sea conditions for every route on your trip." />
    <div className="card row" style={{ alignItems: 'flex-end', marginBottom: 18 }}>
      <div className="field grow" style={{ margin: 0 }}><label htmlFor="wo">From</label><select id="wo" value={o} onChange={(e) => { setO(e.target.value); setD(''); setRows(null) }}><option value="">Choose...</option>{meta.origins.map((x) => <option key={x}>{x}</option>)}</select></div>
      <div className="field grow" style={{ margin: 0 }}><label htmlFor="wd">To</label><select id="wd" value={d} onChange={(e) => setD(e.target.value)} disabled={!o}><option value="">Choose...</option>{(meta.pairs[o] || []).map((x) => <option key={x}>{x}</option>)}</select></div>
      <button className="btn primary" disabled={!o || !d} onClick={check}>Check weather</button></div>
    <ErrorBox error={err} />
    {rows && <div className="grid g3">{rows.map((w) => <div className="card" key={w.route_id}><div className="row between"><h3 style={{ margin: 0 }}>{w.route_id}</h3><RiskPill level={w.risk} /></div><div className="muted small">{w.region}</div><p style={{ margin: '10px 0 4px', fontWeight: 600 }}>{w.condition}</p>
      <dl className="kv"><dt>Wind</dt><dd>{w.wind_speed_knots} knots</dd><dt>Waves</dt><dd>{w.wave_height_m} m</dd><dt>Visibility</dt><dd>{w.visibility_km} km</dd><dt>Storm chance</dt><dd>{w.storm_probability_percent}%</dd><dt>Transit</dt><dd>{w.transit_days} days</dd></dl><p className="small" style={{ marginTop: 8 }}>{w.advice}</p></div>)}</div>}
  </div>)
}
