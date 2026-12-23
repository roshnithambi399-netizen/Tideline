import { useState, useEffect } from 'react'

const P = {
  home: 'M3 11l9-8 9 8v10a1 1 0 01-1 1h-5v-6H9v6H4a1 1 0 01-1-1z',
  plus: 'M12 5v14M5 12h14',
  list: 'M8 6h13M8 12h13M8 18h13M3 6h.01M3 12h.01M3 18h.01',
  pin: 'M12 21s7-6.2 7-11a7 7 0 10-14 0c0 4.8 7 11 7 11zM12 12a2 2 0 100-4 2 2 0 000 4',
  cloud: 'M7 18a5 5 0 110-10 6 6 0 0111.5 1.5A4.2 4.2 0 0118 18z',
  help: 'M12 22a10 10 0 110-20 10 10 0 010 20zM9.5 9a2.5 2.5 0 114 2c-1 .8-1.5 1.2-1.5 2.5M12 17h.01',
  user: 'M12 12a4 4 0 100-8 4 4 0 000 8zM4 21a8 8 0 0116 0',
  chart: 'M4 20V10M10 20V4M16 20v-8M22 20H2',
  inbox: 'M3 13l3-8h12l3 8v6H3zM3 13h5l1 3h6l1-3h5',
  tag: 'M3 12V3h9l9 9-9 9z M7.5 7.5h.01',
  users: 'M16 20v-2a4 4 0 00-4-4H6a4 4 0 00-4 4v2M9 10a4 4 0 100-8 4 4 0 000 8zM22 20v-2a4 4 0 00-3-3.9M16 2.1a4 4 0 010 7.8',
  cpu: 'M9 3v3M15 3v3M9 18v3M15 18v3M3 9h3M3 15h3M18 9h3M18 15h3M7 6h10a1 1 0 011 1v10a1 1 0 01-1 1H7a1 1 0 01-1-1V7a1 1 0 011-1zM10 10h4v4h-4z',
  log: 'M9 12h6M9 16h6M7 3h8l4 4v14H7zM15 3v4h4',
  bell: 'M18 8a6 6 0 10-12 0c0 7-3 9-3 9h18s-3-2-3-9M13.7 21a2 2 0 01-3.4 0',
  sun: 'M12 17a5 5 0 100-10 5 5 0 000 10zM12 1v2M12 21v2M4.2 4.2l1.4 1.4M18.4 18.4l1.4 1.4M1 12h2M21 12h2M4.2 19.8l1.4-1.4M18.4 5.6l1.4-1.4',
  moon: 'M21 12.8A9 9 0 1111.2 3a7 7 0 009.8 9.8z',
  menu: 'M3 6h18M3 12h18M3 18h18',
  check: 'M5 13l4 4L19 7', x: 'M6 6l12 12M18 6L6 18', clock: 'M12 22a10 10 0 110-20 10 10 0 010 20zM12 6v6l4 2',
  ship: 'M2 20c2 0 3-1 5-1s3 1 5 1 3-1 5-1 3 1 5 1M4 17l-1-6 9-3 9 3-1 6M12 8V3h4',
  leaf: 'M5 21c0-9 5-15 16-16 0 11-6 16-14 16M5 21c3-6 6-9 10-11',
  shield: 'M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z', route: 'M6 19a3 3 0 100-6 3 3 0 000 6zM18 11a3 3 0 100-6 3 3 0 000 6zM9 16h5a3 3 0 003-3V11',
  doc: 'M7 3h8l4 4v14H7zM15 3v4h4M10 13h6M10 17h6', alert: 'M12 3l10 18H2zM12 10v5M12 18h.01', send: 'M22 2L11 13M22 2l-7 20-4-9-9-4z', logout: 'M15 17l5-5-5-5M20 12H9M12 21H4a1 1 0 01-1-1V4a1 1 0 011-1h8',
  truck: 'M1 6h13v10H1zM14 10h4l4 3v3h-8zM6 20a2 2 0 100-4 2 2 0 000 4zM18 20a2 2 0 100-4 2 2 0 000 4',
  star: 'M12 2.5l2.9 6.3 6.9.7-5.2 4.6 1.5 6.8L12 17.3l-6.1 3.6 1.5-6.8-5.2-4.6 6.9-.7z', edit: 'M4 20h4L19 9l-4-4L4 16zM14 6l4 4', trash: 'M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13',
  mail: 'M3 5h18v14H3zM3 7l9 7 9-7', db: 'M4 6c0-1.7 3.6-3 8-3s8 1.3 8 3-3.6 3-8 3-8-1.3-8-3zM4 6v6c0 1.7 3.6 3 8 3s8-1.3 8-3V6M4 12v6c0 1.7 3.6 3 8 3s8-1.3 8-3v-6',
  download: 'M12 3v12M7 10l5 5 5-5M4 21h16', sparkle: 'M12 3l2 6 6 2-6 2-2 6-2-6-6-2 6-2z', dollar: 'M12 2v20M17 6H9.5a3.5 3.5 0 000 7h5a3.5 3.5 0 010 7H6',
}
export function Icon({ name, size = 20 }) {
  return <svg viewBox="0 0 24 24" width={size} height={size} fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d={P[name] || ''} /></svg>
}

export const money = (n, d = 0) => (n == null ? '-' : '$' + Number(n).toLocaleString('en-US', { minimumFractionDigits: d, maximumFractionDigits: d }))
export const fdate = (s) => (s ? new Date(s).toLocaleDateString('en-GB', { day: '2-digit', month: 'short', year: 'numeric' }) : '-')
export const ftime = (s) => (s ? new Date(s).toLocaleString('en-GB', { day: '2-digit', month: 'short', hour: '2-digit', minute: '2-digit' }) : '-')

export function Tip({ text }) { return <i className="tip" tabIndex={0} data-tip={text} aria-label={text}>i</i> }

const STATUS = {
  Pending: ['info', 'clock', 'Waiting for review'], 'Under review': ['warn', 'clock', 'Under review'], Approved: ['ok', 'check', 'Approved'], Rejected: ['bad', 'x', 'Rejected'], Cancelled: ['gray', 'x', 'Cancelled'],
}
export function StatusPill({ status }) {
  const [c, i, t] = STATUS[status] || ['gray', 'clock', status]
  return <span className={`pill ${c}`}><Icon name={i} size={14} />{t}</span>
}
export function RiskPill({ level }) {
  const m = { LOW: ['ok', 'check', 'Low risk'], MEDIUM: ['warn', 'alert', 'Medium risk'], HIGH: ['bad', 'alert', 'High risk'] }[level] || ['gray', 'alert', level]
  return <span className={`pill ${m[0]}`}><Icon name={m[1]} size={14} />{m[2]}</span>
}
export function CustomsPill({ status }) {
  const m = { Valid: ['ok', 'check', 'Customs OK'], Warning: ['warn', 'alert', 'Documents needed'], Restricted: ['bad', 'x', 'Restricted'] }[status] || ['gray', 'alert', status]
  return <span className={`pill ${m[0]}`}><Icon name={m[1]} size={14} />{m[2]}</span>
}
export function Spinner({ text = 'Loading...' }) { return <div className="empty" role="status">{text}</div> }
export function ErrorBox({ error }) { return error ? <div className="err" role="alert">{error}</div> : null }
export function Banner({ title, sub, eyebrow = 'Tideline' }) { return <div className="pagebanner"><div className="eyebrow">{eyebrow}</div><h1>{title}</h1>{sub && <p>{sub}</p>}</div> }

export function useLoad(fn, deps = []) {
  const [state, set] = useState({ data: null, error: '', loading: true })
  const reload = () => { set((s) => ({ ...s, loading: true })); return fn().then((data) => set({ data, error: '', loading: false })).catch((e) => set({ data: null, error: e.message, loading: false })) }
  useEffect(() => { reload() }, deps) // eslint-disable-line
  return { ...state, reload }
}

export const STAGES = ['Ordered', 'Shipped / In Transit', 'Out for Delivery', 'Delivered']
const STAGE_ICON = ['doc', 'ship', 'truck', 'check']
export function StageProgress({ stage, exception }) {
  const idx = STAGES.indexOf(stage)
  return (
    <div>
      <div className="stagegrid" role="list" aria-label="Shipment stages">
        {STAGES.map((s, i) => {
          const st = i < idx || (i === idx && stage === 'Delivered') ? 'done' : i === idx ? 'now' : 'wait'
          return (
            <div key={s} role="listitem" className={`stile ${st}`} aria-current={st === 'now' ? 'step' : undefined}>
              <span className="si"><Icon name={st === 'done' ? 'check' : STAGE_ICON[i]} size={22} /></span>
              <b>{s}</b><small>{st === 'done' ? 'Done' : st === 'now' ? 'In progress' : 'Waiting'}</small>
            </div>)
        })}
      </div>
      {exception && <div className="warnbox" style={{ marginTop: 10 }}><b>Exception:</b> {exception}</div>}
    </div>
  )
}
