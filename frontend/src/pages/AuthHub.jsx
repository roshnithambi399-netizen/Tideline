import { Link, useNavigate } from 'react-router-dom'
import AuthPanel from './AuthPanel'
import { Icon } from '../ui'

/** One centred card. A Customer / Admin toggle on top (same style as Sign in / Create account) switches the side. */
export default function AuthHub({ focus }) {
  const nav = useNavigate(); const side = focus === 'admin' ? 'admin' : 'user'
  const pick = (s) => { if (s !== side) nav(s === 'admin' ? '/admin/login' : '/login', { replace: true }) }
  return (
    <div className="hub bg-hero">
      <header className="hubtop"><Link to="/" className="hubbrand">Tideline</Link><Link to="/" className="btn sm ghost" style={{ color: '#fff', borderColor: 'rgba(255,255,255,.3)' }}>Back to home</Link></header>
      <main className="hubmain">
        <div className="hubintro"><h1>Welcome to Tideline</h1><p>Clients get quotes and track shipments. The Tideline team reviews and approves.</p></div>
        <div className="hubsingle">
          <div className="tabs sidetabs" role="tablist" aria-label="Choose your side">
            <button type="button" role="tab" aria-selected={side === 'user'} className={side === 'user' ? 'on' : ''} onClick={() => pick('user')}><Icon name="user" size={16} /> Customer</button>
            <button type="button" role="tab" aria-selected={side === 'admin'} className={side === 'admin' ? 'on' : ''} onClick={() => pick('admin')}><Icon name="shield" size={16} /> Admin</button>
          </div>
          <AuthPanel key={side} portal={side} />
        </div>
      </main>
    </div>
  )
}
