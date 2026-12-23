import { Link, useNavigate } from 'react-router-dom'
import { api } from '../../api'
import { Banner, useLoad, money, StatusPill, Spinner, ErrorBox, Icon, Tip, fdate } from '../../ui'
import { BarChart } from '../../components/Charts'

export default function AdminDashboard() {
  const nav = useNavigate(); const { data: d, error } = useLoad(() => api('/admin/dashboard'))
  if (error) return <ErrorBox error={error} />
  if (!d) return <Spinner />
  const s = d.sustainability; const any = d.monthly.some((m) => m.revenue > 0)
  return (<div><Banner title="Dashboard" sub="What needs attention today." />
    <div className="grid g4" style={{ marginBottom: 20 }}>
      <Link to="/admin/requests?status=Pending" className="card stat"><span className="v">{d.counts.Pending + d.counts['Under review']}</span><span className="l"><Icon name="clock" size={14} /> Waiting for decision</span></Link>
      <Link to="/admin/requests?status=Approved" className="card stat"><span className="v">{d.counts.Approved}</span><span className="l"><Icon name="check" size={14} /> Approved</span></Link>
      <Link to="/admin/requests?status=Rejected" className="card stat"><span className="v">{d.counts.Rejected}</span><span className="l"><Icon name="x" size={14} /> Rejected</span></Link>
      <div className="card stat"><span className="v">{money(d.revenue_this_month)}</span><span className="l">Revenue this month</span></div></div>
    <div className="grid g2" style={{ alignItems: 'start' }}>
      <div className="card"><h3>Monthly revenue (last 12 months)</h3>{any ? <BarChart data={d.monthly} /> : <div className="empty">No approved quotes yet, so there is no revenue to chart. It appears here as soon as you approve quotes.</div>}
        <div className="row" style={{ marginTop: 10 }}><span>Total revenue <b>{money(d.total_revenue)}</b></span><span>Our profit <b>{money(d.total_profit)}</b></span></div></div>
      <div className="card"><h3><Icon name="leaf" size={20} /> Sustainability <Tip text="CO2 is estimated from distance and stops for all approved shipments. Green Offset is the optional add-on customers can buy." /></h3>
        <div className="grid g2"><div className="stat"><span className="v">{s.total_co2_t} t</span><span className="l">Total CO2, approved shipments</span></div><div className="stat"><span className="v">{s.avg_co2_per_container_t} t</span><span className="l">Average per container</span></div>
          <div className="stat"><span className="v">{s.offset_shipments}</span><span className="l">Shipments with Green Offset</span></div><div className="stat"><span className="v">{money(s.offset_revenue_usd)}</span><span className="l">Offset revenue</span></div></div></div></div>
    <div className="grid g2" style={{ marginTop: 16, alignItems: 'start' }}>
      <div className="card"><h3>Newest requests</h3>{d.recent.length === 0 ? <div className="empty">No requests yet.</div> : <div className="tablewrap"><table><tbody>{d.recent.map((r) => <tr key={r.id} className="clickable" onClick={() => nav(`/admin/requests/${r.id}`)}><td><b>{r.ref}</b><div className="muted small">{r.user_email}</div></td><td>{r.origin} to {r.destination}</td><td><StatusPill status={r.status} /></td><td className="num">{money(r.total_usd)}</td></tr>)}</tbody></table></div>}</div>
      <div className="card"><h3>Most booked routes</h3>{d.top_routes.length === 0 ? <div className="empty">Nothing yet.</div> : d.top_routes.map((r) => <div className="row between" key={r.route_id} style={{ padding: '6px 0' }}><b>{r.route_id}</b><span>{r.count} approved</span></div>)}<p className="muted small">{d.users} customers registered.</p></div></div>
  </div>)
}
