import { useState, useEffect, useMemo } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import { api } from '../../api'
import { Banner, ErrorBox, Tip, money, RiskPill, CustomsPill, Icon, Spinner } from '../../ui'
import RouteMap, { ROUTE_COLORS, SELECTED } from '../../components/RouteMap'
import { chatContext } from '../../components/Chatbot'

const SORTS = [['best', 'Best overall'], ['fast', 'Fastest'], ['cheap', 'Cheapest'], ['eco', 'Lowest CO2'], ['risk', 'Lowest risk']]
const sorter = { best: (a, b) => b.score - a.score, fast: (a, b) => a.transit_days - b.transit_days || a.total_usd - b.total_usd, cheap: (a, b) => a.total_usd - b.total_usd, eco: (a, b) => a.co2_total_t - b.co2_total_t, risk: (a, b) => a.risk_score - b.risk_score }
const DOCS = [['commercial_invoice', 'Commercial Invoice', 'The seller\'s bill for the goods.'], ['packing_list', 'Packing List', 'What is inside each container.'], ['certificate_of_origin', 'Certificate of Origin', 'Shows which country the goods were made in.'], ['hs_code', 'HS Code', 'A number that tells customs what the product is (for example 8517 for phones).']]

export default function NewQuote() {
  const loc = useLocation(); const nav = useNavigate()
  const [meta, setMeta] = useState(null); const [step, setStep] = useState(1)
  const [trip, setTrip] = useState({ origin: '', destination: '', cargo: '', containers: 1, green_offset: false })
  const [cmp, setCmp] = useState(null); const [sel, setSel] = useState(null); const [sort, setSort] = useState('best')
  const [showAll, setShowAll] = useState(false); const [insight, setInsight] = useState(''); const [docs, setDocs] = useState({}); const [notes, setNotes] = useState(''); const [err, setErr] = useState(''); const [busy, setBusy] = useState(false)

  useEffect(() => { api('/meta').then((m) => { setMeta(m); const p = loc.state?.prefill || loc.state?.copy; if (p) { const merged = { ...trip, ...Object.fromEntries(Object.entries(p).filter(([, v]) => v != null && v !== '')) }; setTrip(merged); if (loc.state?.autorun && merged.origin && merged.destination && merged.cargo) loadCompare(merged, false).then((c) => c && setStep(2)) } }).catch((e) => setErr(e.message)) }, [])
  const dests = useMemo(() => (meta && trip.origin ? meta.pairs[trip.origin] || [] : []), [meta, trip.origin])
  const ok1 = trip.origin && trip.destination && trip.cargo && trip.containers >= 1 && trip.containers <= 500

  const loadCompare = async (t = trip, keep = true) => {
    setErr(''); setBusy(true)
    try {
      const c = await api('/compare', { method: 'POST', body: { ...t, containers: Number(t.containers) } }); setCmp(c)
      const ranked = [...c.routes].sort(sorter.best); chatContext.summary = { origin: c.origin, destination: c.destination, cargo: c.cargo, containers: c.containers, bestRoute: c.best_route_id, second: ranked.find((r) => r.route_id !== c.best_route_id)?.route_id, why_best: c.why_best,
        routes: c.routes.map((r) => ({ id: r.route_id, price: r.total_usd, days: r.transit_days, stops: r.stops, co2_t: r.co2_total_t, risk: r.risk_level, customs: r.customs.status, missing_docs: r.customs.missing, score: r.score, badges: r.badges })) }
      setInsight(''); api('/insight', { method: 'POST', body: { context: chatContext.summary } }).then((r) => setInsight(r.insight || '')).catch(() => {})
      setSel((s) => (keep && s && c.routes.some((r) => r.route_id === s && !r.restricted) ? s : c.best_route_id)); return c
    } catch (e) { setErr(e.message) } finally { setBusy(false) }
  }
  const toStep2 = async () => { const c = await loadCompare(trip, false); if (c) setStep(2) }
  const toggleOffset = (v) => { const t = { ...trip, green_offset: v }; setTrip(t); if (cmp) loadCompare(t) }
  const route = cmp?.routes.find((r) => r.route_id === sel)
  const sorted = cmp ? [...cmp.routes].sort(sorter[sort]) : []
  const need = route ? [...route.customs.missing.map((m) => m.toLowerCase().replace(/ /g, '_')), 'hs_code'] : []
  const cleared = route && need.every((k) => docs[k])
  const submit = async () => {
    setErr(''); setBusy(true)
    try { const q = await api('/quotes', { method: 'POST', body: { ...trip, containers: Number(trip.containers), route_id: sel, docs, notes } }); nav(`/app/quotes/${q.id}`, { state: { justSent: true } }) }
    catch (e) { setErr(e.message) } finally { setBusy(false) }
  }
  // Keep the assistant in step with the selected route, documents and notes.
  useEffect(() => {
    chatContext.current = route ? { step, green_offset: trip.green_offset, notes, documents_ticked: Object.keys(docs).filter((k) => docs[k]), documents_needed: need,
      selected: { route_id: route.route_id, price: route.price, transit_days: route.transit_days, distance_nm: route.distance_nm, stops: route.stops, co2_t: route.co2_total_t, risk: route.risk_level, weather: route.weather, customs: route.customs, hubs: route.hubs.map((h) => h.name) } } : null
  })
  useEffect(() => () => { chatContext.current = null; chatContext.summary = {} }, [])
  if (!meta) return <Spinner />
  return (
    <div>
      <Banner eyebrow="Route studio" title="Plan your voyage" sub="Three quick steps. You can go back at any time." />
      <div className="steps" aria-label="Progress">
        {['Shipment details', 'Compare and choose route', 'Documents and submit'].map((s, i) => (<div key={s} className={`step ${step === i + 1 ? 'on' : step > i + 1 ? 'done' : ''}`} aria-current={step === i + 1 ? 'step' : undefined}><span className="n">{step > i + 1 ? '✓' : i + 1}</span>{s}</div>))}
      </div>
      <ErrorBox error={err} />
      {step === 1 && (
        <div className="card" style={{ maxWidth: 720 }}>
          <div className="grid g2">
            <div className="field"><label htmlFor="o">From (origin port)</label><select id="o" value={trip.origin} onChange={(e) => setTrip({ ...trip, origin: e.target.value, destination: '' })}><option value="">Choose...</option>{meta.origins.map((o) => <option key={o}>{o}</option>)}</select></div>
            <div className="field"><label htmlFor="d">To (destination port)</label><select id="d" value={trip.destination} onChange={(e) => setTrip({ ...trip, destination: e.target.value })} disabled={!trip.origin}><option value="">{trip.origin ? 'Choose...' : 'Pick the origin first'}</option>{dests.map((o) => <option key={o}>{o}</option>)}</select></div>
            <div className="field"><label htmlFor="c">What are you shipping?</label><select id="c" value={trip.cargo} onChange={(e) => setTrip({ ...trip, cargo: e.target.value })}><option value="">Choose...</option>{meta.cargos.map((o) => <option key={o}>{o}</option>)}</select></div>
            <div className="field"><label htmlFor="n">How many containers?</label><input id="n" type="number" min="1" max="500" value={trip.containers} onChange={(e) => setTrip({ ...trip, containers: e.target.value })} /><div className="hint">Between 1 and 500.</div></div>
          </div>
          <label style={{ display: 'flex', gap: 10, alignItems: 'center', fontWeight: 500 }}><input type="checkbox" checked={trip.green_offset} onChange={(e) => setTrip({ ...trip, green_offset: e.target.checked })} /> Add a Green Offset (+${meta.offset_rate} per tonne of CO2)<Tip text="We pay for projects that remove the same amount of CO2 your shipment produces. It is optional and shown as its own line on your quote." /></label>
          <div style={{ marginTop: 20 }}><button className="btn primary lg" disabled={!ok1 || busy} onClick={toStep2}>{busy ? 'Finding routes...' : 'Find routes'}</button></div>
        </div>
      )}
      {step === 2 && cmp && (
        <div className="col">
          <div className="infobox"><b>Recommended: {cmp.best_route_id || 'none'}.</b> {cmp.why_best}{insight && <details className="rl-ai"><summary>Gemini voyage insight</summary>{insight}</details>}</div>
          <div className="row between">
            <div className="row" role="group" aria-label="Sort routes">{SORTS.map(([k, l]) => <button key={k} className={`btn sm ${sort === k ? 'primary' : ''}`} aria-pressed={sort === k} onClick={() => setSort(k)}>{l}</button>)}
              <Tip text="Sorting only changes the order of the list. The recommended route stays the same." /></div>
            <label style={{ display: 'flex', gap: 8, alignItems: 'center', margin: 0, fontWeight: 500 }}><input type="checkbox" checked={trip.green_offset} onChange={(e) => toggleOffset(e.target.checked)} /> Green Offset (+${meta.offset_rate}/t CO2)</label>
          </div>
          <div className="rc-grid" role="radiogroup" aria-label="Available routes">
            {sorted.filter((r, i) => showAll || i < 6 || r.route_id === sel).map((r) => {
              const isSel = r.route_id === sel; const isBest = r.route_id === cmp.best_route_id
              const idx = cmp.routes.findIndex((x) => x.route_id === r.route_id); const col = isSel ? SELECTED : ROUTE_COLORS[idx % ROUTE_COLORS.length]
              const pick = () => !r.restricted && setSel(r.route_id); const d = r.diff_vs_best
              const tags = r.badges.filter((t) => t !== 'Best overall')
              return (
                <div key={r.route_id} className={`rc ${isSel ? 'sel' : ''} ${r.restricted ? 'off' : ''}`} style={{ '--rc': col }} role="radio" aria-checked={isSel} aria-disabled={r.restricted} tabIndex={r.restricted ? -1 : 0}
                  onClick={pick} onKeyDown={(e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); pick() } }}>
                  <div className="rc-top"><span className="rc-name"><i />{r.route_id}</span>{isBest && <span className="rc-best">Recommended</span>}</div>
                  <div className="rc-price">{money(r.total_usd)}</div>
                  <div className="rc-sub">{r.restricted ? 'Cannot be quoted online' : !isBest && d ? `${d.price_usd >= 0 ? '+' : '-'}${money(Math.abs(d.price_usd))} · ${d.days >= 0 ? '+' : '-'}${Math.abs(d.days)} days vs best` : r.route_type}</div>
                  <dl className="rc-stats"><div><dt>Days</dt><dd>{r.transit_days}</dd></div><div><dt>Stops</dt><dd>{r.stops}</dd></div><div><dt>CO2 (t)</dt><dd>{r.co2_total_t}</dd></div></dl>
                  <div className="rc-foot"><RiskPill level={r.risk_level} /><span>Score <b>{Math.round(r.score)}</b></span></div>
                  {tags.length > 0 && <div className="rc-tags">{tags.map((t) => <span key={t}>{t}</span>)}</div>}
                  {isSel && <div className="rc-more"><span>{r.distance_nm.toLocaleString()} nautical miles</span><CustomsPill status={r.customs.status} /></div>}
                </div>)
            })}
          </div>
          {sorted.length > 6 && <button className="btn sm" style={{ alignSelf: 'center' }} onClick={() => setShowAll(!showAll)}>{showAll ? 'Show fewer routes' : `Show all ${sorted.length} routes`}</button>}
          <div className="small muted">Stops are places where your container moves to another ship. Score weighs speed 40%, distance 25% and stops 35%.</div>
          <div className="card">
            <div className="row between"><h3 style={{ margin: 0 }}>Map of all routes</h3></div>
            <p className="muted small">Sea lanes are estimates. Click a line or a route box to choose it. Click a dot to see the port stop, how busy it is (estimated) and the weather.</p>
            <RouteMap data={cmp} selected={sel} onSelect={(id) => { const r = cmp.routes.find((x) => x.route_id === id); if (r && !r.restricted) setSel(id) }} />
            {route?.shares_lane_with?.length > 0 && <div className="infobox" style={{ marginTop: 10 }}>{route.route_id} follows the same estimated sea lane as {route.shares_lane_with.join(', ')}. They differ in price, stops and timing, but we do not draw made-up differences on the map.</div>}
            {route && route.hubs.length > 0 && <div className="small muted" style={{ marginTop: 8 }}>Stops on {route.route_id}: {route.hubs.map((h) => `${h.name} (${h.congestion.level} congestion)`).join(' then ')}. Congestion is estimated.</div>}
          </div>
          <div className="row between sticky-total"><button className="btn" onClick={() => setStep(1)}>Back</button>
            <div className="row"><div>{route && <><span className="muted small">{sel}</span> <b style={{ fontSize: '1.3rem' }}>{money(route.total_usd)}</b></>}</div><button className="btn primary lg" disabled={!route || route.restricted} onClick={() => setStep(3)}>Choose {sel || 'a route'}</button></div></div>
        </div>
      )}
      {step === 3 && cmp && route && (
        <div className="grid g2" style={{ alignItems: 'start' }}>
          <div className="col">
            <div className="card">
              <div className="row between"><h3 style={{ margin: 0 }}>Customs documents</h3><CustomsPill status={cleared && route.customs.status !== 'Restricted' ? 'Valid' : route.customs.status} /></div>
              {route.customs.status === 'Valid' && <p className="muted small">Good news: no documents are flagged for this route and cargo. Please still add your HS code.</p>}
              {route.customs.status === 'Warning' && !cleared && <div className="warnbox" style={{ margin: '10px 0' }}>Customs flagged missing documents: <b>{route.customs.missing.join(', ')}</b>. Tick them off below once you have them and the warning clears.</div>}
              {cleared && route.customs.status !== 'Valid' && <div className="okmsg" style={{ margin: '10px 0' }}><Icon name="check" size={16} /> All flagged documents are ready. The customs warning is cleared.</div>}
              <div className="checklist">
                {DOCS.map(([k, label, help]) => {
                  const flagged = need.includes(k); const have = !!docs[k]
                  return (<label key={k} className={have ? 'ok' : ''}><input type="checkbox" checked={have} onChange={(e) => setDocs({ ...docs, [k]: e.target.checked ? (k === 'hs_code' ? (docs[k] || '') || true : true) : false })} />
                    <span className="grow"><b>{label}</b> {flagged && !have && <span className="pill warn">Needed</span>}<div className="muted small">{help}</div>
                      {k === 'hs_code' && have && <input style={{ marginTop: 6 }} placeholder="Type the HS code, e.g. 8517" value={typeof docs.hs_code === 'string' ? docs.hs_code : ''} onChange={(e) => setDocs({ ...docs, hs_code: e.target.value || true })} onClick={(e) => e.preventDefault()} />}
                      {k !== 'hs_code' && <input type="file" className="small" style={{ marginTop: 6, minHeight: 0, padding: 6 }} onClick={(e) => e.stopPropagation()} onChange={(e) => e.target.files[0] && setDocs({ ...docs, [k]: true, files: { ...(docs.files || {}), [k]: e.target.files[0].name } })} aria-label={`Attach ${label} (optional)`} />}
                    </span></label>)
                })}
              </div>
              <p className="muted small">Attaching a file is optional and only records that you have the document. It is not uploaded or checked for legal compliance.</p>
            </div>
            <div className="card"><label htmlFor="notes">Notes for our team (optional)</label><textarea id="notes" rows={3} maxLength={500} value={notes} onChange={(e) => setNotes(e.target.value)} placeholder="Pick-up date, special handling, anything we should know." /></div>
          </div>
          <div className="card">
            <h3>Your quote</h3>
            <dl className="kv"><dt>Trip</dt><dd>{cmp.origin} to {cmp.destination}</dd><dt>Cargo</dt><dd>{cmp.containers} x {cmp.cargo}</dd><dt>Route</dt><dd>{route.route_id}: {route.transit_days} days, {route.stops} stop(s)</dd></dl>
            <table style={{ marginTop: 12 }}><tbody>
              <tr><td>Freight ({cmp.containers} x {money(route.price.per_container.selling_price_usd, 2)})</td><td className="num">{money(route.price.freight_total_usd, 2)}</td></tr>
              {route.price.offset_usd > 0 && <tr><td>Green Offset ({route.co2_total_t} t x ${route.price.offset_rate_usd_per_t})</td><td className="num">{money(route.price.offset_usd, 2)}</td></tr>}
              <tr><td><b>Total</b></td><td className="num"><b style={{ fontSize: '1.3rem' }}>{money(route.total_usd, 2)}</b></td></tr></tbody></table>
            <div className="okmsg" style={{ marginTop: 12 }}><Icon name="leaf" size={16} /> Carbon footprint: <b>{route.co2_total_t} t CO2</b> ({route.co2_per_container_t} t per container){route.price.offset_usd > 0 ? '. Offset included.' : '.'}</div>
            <p className="muted small">Our team reviews every request. You can follow its status under My Quotes.</p>
            <div className="row between"><button className="btn" onClick={() => setStep(2)}>Back</button><button className="btn primary lg" disabled={busy || route.restricted} onClick={submit}>{busy ? 'Sending...' : 'Submit quote request'}</button></div>
          </div>
        </div>
      )}
    </div>
  )
}
