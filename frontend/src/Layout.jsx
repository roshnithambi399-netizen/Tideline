import { useState, useEffect } from 'react'
import { NavLink, Outlet, useNavigate, Link, useLocation } from 'react-router-dom'
import { useAuth } from './auth'
import { api } from './api'
import { Icon, ftime } from './ui'
import { useTheme } from './theme'
import Chatbot from './components/Chatbot'

const USER_NAV = [['/app', 'Command Center', 'home', true], ['/app/new', 'Route Studio', 'plus'], ['/app/quotes', 'My Quotes', 'list'], ['/app/track', 'Track Shipment', 'ship'], ['/app/weather', 'Weather Check', 'cloud'], ['/app/reviews', 'Reviews', 'star'], ['/app/help', 'Help', 'help'], ['/app/profile', 'My Profile', 'user']]
const ADMIN_NAV = [['/admin', 'Dashboard', 'chart', true], ['/admin/requests', 'Requests', 'inbox'], ['/admin/pricing', 'Pricing', 'tag'], ['/admin/reviews', 'Reviews', 'star'], ['/admin/people', 'People', 'users'], ['/admin/agents', 'Agent Health', 'cpu'], ['/admin/activity', 'Activity Log', 'log'], ['/admin/database', 'Database', 'db']]

export default function Layout({ admin }) {
  const { user, logout } = useAuth(); const nav = useNavigate(); const loc = useLocation()
  const [open, setOpen] = useState(false); const [theme, toggle] = useTheme()
  const [notes, setNotes] = useState([]); const [showN, setShowN] = useState(false); const [ann, setAnn] = useState([])
  const items = admin ? ADMIN_NAV : USER_NAV
  const TITLES = { '/app': 'Command Center', '/app/new': 'Route Studio', '/app/quotes': 'My Quotations', '/app/track': 'Track Shipment', '/app/weather': 'Weather Check', '/app/reviews': 'Reviews', '/app/help': 'Help', '/app/profile': 'My Profile', '/admin': 'Admin Dashboard', '/admin/requests': 'Requests', '/admin/reviews': 'Reviews', '/admin/pricing': 'Pricing', '/admin/people': 'People', '/admin/agents': 'Agent Health', '/admin/activity': 'Activity Log', '/admin/database': 'Database', '/admin/profile': 'My Profile' }
  const title = TITLES[loc.pathname] || (loc.pathname.includes('/quotes/') ? 'Quotation' : loc.pathname.includes('/requests/') ? 'Request' : 'Workspace')
  const who = user.name || user.company || user.email || '?'; const first = who.split(' ')[0]
  useEffect(() => { setOpen(false); setShowN(false) }, [loc.pathname])
  const loadNotes = () => api('/notifications').then(setNotes).catch(() => {})
  useEffect(() => { loadNotes(); const t = setInterval(loadNotes, 30000); api('/meta').then((m) => setAnn(m.announcements)).catch(() => {}); return () => clearInterval(t) }, [])
  const unread = notes.filter((n) => !n.read).length
  const openN = () => { setShowN(!showN); if (!showN && unread) api('/notifications/read', { method: 'POST' }).then(() => setTimeout(loadNotes, 1500)) }
  return (
    <div className="shell">
      {open && <div className="scrim" onClick={() => setOpen(false)} />}
      <aside className={`side ${open ? 'open' : ''}`} aria-label="Main menu">
        <Link to={admin ? '/admin' : '/app'} className="brand"><img src="/favicon.svg" width="40" height="40" alt="" /><span><b>Tideline</b><small>FREIGHT INTELLIGENCE</small></span></Link>
        <div className="profilecard"><div className="avatar">{who[0].toUpperCase()}</div><div style={{ minWidth: 0 }}><b>{first}</b><small>{admin ? (user.is_main_admin ? 'Main admin' : 'Admin') : 'Customer'}</small></div></div>
        <nav>
          {admin && <div className="group">ADMIN</div>}
          {items.map(([to, label, icon, end]) => (
            <NavLink key={to} to={to} end={end} className={({ isActive }) => 'navlink' + (isActive ? ' active' : '')}><Icon name={icon} />{label}</NavLink>
          ))}
        </nav>
        <div className="foot">
          <div className="status">ALL SYSTEMS NOMINAL</div>
          <button className="btn sm ghost" style={{ color: '#fff', borderColor: 'rgba(255,255,255,.2)', width: '100%', justifyContent: 'flex-start' }} onClick={() => { logout(); nav(admin ? '/admin/login' : '/login') }}><Icon name="logout" size={16} />Sign out</button>
        </div>
      </aside>
      <div className="main">
        <header className="topbar">
          <button className="iconbtn menu-btn" onClick={() => setOpen(true)} aria-label="Open menu"><Icon name="menu" /></button>
          <div className="crumb grow"><small>Tideline / {admin ? 'Admin' : 'Workspace'}</small><b>{title}</b></div>
          <span className="livepill">LIVE SYSTEMS</span>
          <button className="iconbtn" onClick={toggle} aria-label={`Switch to ${theme === 'dark' ? 'light' : 'dark'} theme`} title="Light / dark"><Icon name={theme === 'dark' ? 'sun' : 'moon'} /></button>
          <div style={{ position: 'relative' }}>
            <button className="iconbtn" onClick={openN} aria-label={`Notifications${unread ? `, ${unread} new` : ''}`}><Icon name="bell" />{unread > 0 && <span className="dot">{unread}</span>}</button>
            {showN && (
              <div className="popover" role="dialog" aria-label="Notifications">
                {notes.length === 0 && <div className="item muted">No notifications yet.</div>}
                {notes.map((n) => (<div key={n.id} className={`item ${n.read ? '' : 'unread'}`}><b>{n.title}</b><div>{n.body}</div><div className="muted small">{ftime(n.at)}{n.link && <> · <Link to={n.link}>Open</Link></>}</div></div>))}
              </div>
            )}
          </div>
          <Link to={admin ? '/admin/profile' : '/app/profile'} className="avatar sm" aria-label="My profile" style={{ textDecoration: 'none' }}>{who[0].toUpperCase()}</Link>
        </header>
        {ann.length > 0 && <div className="notice-bar" role="status">{ann[0]}</div>}
        <main className="page"><Outlet /></main>
      </div>
      {!admin && <Chatbot />}
    </div>
  )
}
