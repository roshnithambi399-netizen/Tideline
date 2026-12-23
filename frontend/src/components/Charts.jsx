import { money } from '../ui'
export function BarChart({ data, k1 = 'revenue', k2 = 'profit', label = (d) => d.month.slice(5) }) {
  const max = Math.max(1, ...data.map((d) => d[k1]))
  const mn = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
  return (
    <div>
      <div className="bars" role="img" aria-label="Monthly revenue bar chart">
        {data.map((d) => (
          <div className="b" key={d.month} title={`${d.month}: revenue ${money(d[k1])}, profit ${money(d[k2])}`}>
            <span className="val">{d[k1] ? money(d[k1] >= 1000 ? Math.round(d[k1] / 1000) * 1000 : d[k1]).replace(/,000$/, 'k') : ''}</span>
            <div className="col2" style={{ height: `${(d[k1] / max) * 100 * 0.78}%` }} />
            <div className="col2 p" style={{ height: `${(d[k2] / max) * 100 * 0.78}%`, marginTop: -6, borderRadius: 0, opacity: .9, display: 'none' }} />
            <span className="lbl">{mn[Number(d.month.slice(5)) - 1]}</span>
          </div>))}
      </div>
      <div className="legend" style={{ marginTop: 8 }}><span><i style={{ background: 'var(--primary)' }} />Revenue (approved quotes)</span></div>
    </div>
  )
}
export function Meter({ value, max, color = 'var(--primary)' }) {
  return <div style={{ height: 8, background: 'var(--line)', borderRadius: 99 }}><div style={{ width: `${Math.min(100, (value / (max || 1)) * 100)}%`, height: 8, borderRadius: 99, background: color }} /></div>
}
