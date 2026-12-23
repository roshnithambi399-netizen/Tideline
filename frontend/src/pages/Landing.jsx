import { Link } from 'react-router-dom'
import { useEffect, useState } from 'react'
import { api } from '../api'
import { Icon } from '../ui'
import { useTheme } from '../theme'

const FEATURES = [
  ['route', 'Every route, side by side', 'See all available routes for your trip in one table. Tideline highlights the best one and explains why.'],
  ['dollar', 'Clear, honest prices', 'Freight, fuel, port and risk charges are shown plainly. No surprises when your quote is approved.'],
  ['leaf', 'Carbon footprint on every quote', 'Know the CO2 of each route, and add a Green Offset with one tick if you want to.'],
  ['shield', 'Customs readiness check', 'A simple checklist shows which documents you still need before you submit.'],
  ['pin', 'Live-style sea-lane map', 'Follow an estimated sea lane with transshipment stops, weather and port busy-ness.'],
  ['ship', 'Track from order to delivery', 'Ordered, shipped, out for delivery, delivered. You always know where things stand.'],
]
export default function Landing() {
  const [m, setM] = useState(null); const [theme, toggle] = useTheme()
  useEffect(() => { api('/meta').then(setM).catch(() => {}) }, [])
  return (
    <div>
      <section className="hero bg-hero">
        <nav className="lnav">
          <span style={{ display: 'flex', alignItems: 'center', gap: 10, fontFamily: 'var(--display)', fontWeight: 800, fontSize: '1.5rem' }}><img src="/favicon.svg" width="38" height="38" alt="" />Tideline</span>
          <span className="grow" />
          <a className="lk" href="#features">Features</a><a className="lk" href="#how">How it works</a>
          <button className="iconbtn" onClick={toggle} aria-label="Light or dark theme" style={{ background: 'transparent', color: '#fff', borderColor: 'rgba(255,255,255,.3)' }}><Icon name={theme === 'dark' ? 'sun' : 'moon'} /></button>
          <Link className="btn sm" to="/admin/login">Admin sign in</Link>
        </nav>
        <div>
          <h1>Ship smarter. Know your route before you book.</h1>
          <p className="lead">Tideline turns a shipment request into a clear quote: every route compared, the best one recommended, with price, days, CO2 and customs readiness in one place.</p>
          <div className="row" style={{ marginTop: 22 }}>
            <Link className="btn amber lg" to="/login">Get a quote</Link>
            <a className="btn lg ghost" style={{ color: '#fff', borderColor: 'rgba(255,255,255,.5)' }} href="#how">See how it works</a>
          </div>
        </div>
      </section>
      <section className="stripe">
        <div className="grid g4" style={{ textAlign: 'center' }}>
          <div><div className="v">{m?.routes_count ?? 650}</div>routes compared</div>
          <div><div className="v">{m?.origins?.length ?? 30}</div>origin ports</div>
          <div><div className="v">{m?.destinations?.length ?? 23}</div>destination ports</div>
          <div><div className="v">3 steps</div>to a finished quote</div>
        </div>
      </section>
      <section className="section" id="features">
        <h2>Everything you need to quote a shipment</h2>
        <p className="muted" style={{ maxWidth: '60ch' }}>Built for importers, exporters and brokerage teams who want a quote they can understand at a glance.</p>
        <div className="grid g3" style={{ marginTop: 22 }}>
          {FEATURES.map(([i, t, d]) => (<div className="feat" key={t}><div className="ic"><Icon name={i} /></div><h3>{t}</h3><p className="muted" style={{ margin: 0 }}>{d}</p></div>))}
        </div>
      </section>
      <section className="section alt bg-chart" id="how">
        <h2>From request to approved quote</h2>
        <div className="grid g3 how" style={{ marginTop: 22 }}>
          {[['Tell us the trip', 'Pick where from, where to, the cargo and how many containers.'], ['Compare and choose', 'Every route is listed. Sort by fastest, cheapest, greenest or safest, then pick one.'], ['Add documents and send', 'Tick off your documents, submit, and follow the status until it is approved.']].map(([t, d], i) => (
            <div className="s" key={t}><span className="n">{i + 1}</span><div><h3>{t}</h3><p className="muted">{d}</p></div></div>))}
        </div>
        <div className="row" style={{ marginTop: 18 }}><Link className="btn primary lg" to="/login">Create your free account</Link><Link className="btn lg" to="/login">I already have an account</Link></div>
      </section>
      <footer className="lfoot">© Tideline freight intelligence. Sea lanes, port congestion and CO2 figures are estimates to help you compare options.</footer>
    </div>
  )
}
