import { Link } from 'react-router-dom'
import { api } from '../../api'
import { Banner, useLoad, Spinner, ftime } from '../../ui'

export default function Activity() {
  const { data } = useLoad(() => api('/admin/activity'))
  return (<div><Banner title="Activity log" sub="Who did what, and when (latest 100 actions)." />{!data ? <Spinner /> : data.length === 0 ? <div className="card empty">Nothing yet.</div> :
    <div className="tablewrap"><table><thead><tr><th>When</th><th>Quote</th><th>Action</th><th>By</th><th>Note</th></tr></thead><tbody>{data.map((a, i) => <tr key={i}><td className="nowrap">{ftime(a.at)}</td><td><b>{a.ref}</b></td><td>{a.action}</td><td>{a.actor}</td><td>{a.note}</td></tr>)}</tbody></table></div>}</div>)
}
