import { api } from '../../api'
import { Banner, useLoad, Spinner, ErrorBox, ftime, Icon } from '../../ui'

const AGI = { 'Route Agent': 'route', 'Pricing Agent': 'tag', 'Margin Agent': 'chart', 'Customs Agent': 'shield', 'Weather Agent': 'cloud', 'Gemini Agent': 'sparkle', Database: 'db', 'E-mail (OTP and notices)': 'mail', 'Sea-lane map engine': 'pin', 'PDF engine': 'doc' }
const cls = { Healthy: 'ok', Degraded: 'warn', Down: 'bad', 'Not set up': 'warn' }
const ico = { Healthy: 'check', Degraded: 'alert', Down: 'x', 'Not set up': 'alert' }
export default function Agents() {
  const { data, error, reload } = useLoad(() => api('/admin/agents'))
  if (error) return <ErrorBox error={error} />
  if (!data) return <Spinner />
  const Card = ({ a }) => <div className="card"><div className="row between"><div className="row" style={{ gap: 10, flexWrap: 'nowrap' }}><span className={`agico ${a.status === 'Healthy' ? '' : cls[a.status]}`}><Icon name={AGI[a.name] || 'cpu'} /></span><h3 style={{ margin: 0 }}>{a.name}</h3></div><span className={`pill ${cls[a.status]}`}><Icon name={ico[a.status]} size={14} />{a.status}</span></div><p className="muted small" style={{ margin: '6px 0' }}>{a.detail}</p>
    {a.calls !== undefined && <dl className="kv"><dt>Runs</dt><dd>{a.calls}</dd><dt>Errors</dt><dd>{a.errors}</dd><dt>Avg time</dt><dd>{a.avg_ms != null ? `${a.avg_ms} ms` : '-'}</dd><dt>Last run</dt><dd>{a.last_run ? ftime(a.last_run) : 'Not yet'}</dd></dl>}{a.last_error && <div className="err small">Last error: {a.last_error}</div>}</div>
  return (<div><Banner title="Agent health" sub="Is every part of the quoting engine working?" /><div className="row" style={{ marginBottom: 14 }}><button className="btn" onClick={reload}>Refresh</button></div>
    <h3>AI and quoting agents</h3><div className="grid g3" style={{ marginBottom: 22 }}>{data.agents.map((a) => <Card key={a.name} a={a} />)}</div>
    <h3>Services</h3><div className="grid g3">{data.services.map((a) => <Card key={a.name} a={a} />)}</div></div>)
}
