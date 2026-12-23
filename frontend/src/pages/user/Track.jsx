import { Link } from 'react-router-dom'
import { api } from '../../api'
import { Banner, useLoad, StageProgress, Spinner, fdate } from '../../ui'

export default function Track() {
  const { data } = useLoad(() => api('/quotes'))
  if (!data) return <Spinner />
  const ap = data.filter((q) => q.status === 'Approved')
  return (<div><Banner title="Track shipment" sub="Approved quotes become orders. Follow each one here." />
    {ap.length === 0 ? <div className="card empty">No approved quotes yet. Once a quote is approved, its shipment appears here.</div> :
      <div className="col">{ap.map((q) => <div className="card" key={q.id}><div className="row between" style={{ marginBottom: 12 }}><div><b><Link to={`/app/quotes/${q.id}`}>{q.ref}</Link></b><div className="muted small">{q.origin} to {q.destination} · {q.containers} x {q.cargo} · approved {fdate(q.decided_at)}</div></div><b>{q.tracking_stage}</b></div><StageProgress stage={q.tracking_stage} exception={q.exception_note} /></div>)}</div>}
  </div>)
}
