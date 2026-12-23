import { useSearchParams, Link } from 'react-router-dom'
import { useEffect, useState } from 'react'
import { api } from '../api'
import { money, Icon } from '../ui'

export default function Verify() {
  const [p] = useSearchParams(); const [r, setR] = useState(null)
  useEffect(() => { api(`/verify?ref=${encodeURIComponent(p.get('ref') || '')}&sig=${encodeURIComponent(p.get('sig') || '')}`).then(setR).catch(() => setR({ valid: false })) }, [])
  return (
    <div className="bg-port" style={{ minHeight: '100%', display: 'flex', alignItems: 'center', justifyContent: 'center', padding: 20 }}>
      <div className="card" style={{ maxWidth: 440, width: '100%' }}>
        <h2>Tideline quote check</h2>
        {!r && <p className="muted">Checking...</p>}
        {r && r.valid && (<><div className="okmsg"><Icon name="check" size={16} /> This is a genuine, approved Tideline quotation.</div>
          <dl className="kv"><dt>Reference</dt><dd>{r.ref}</dd><dt>Trip</dt><dd>{r.route}</dd><dt>Cargo</dt><dd>{r.containers} x {r.cargo}</dd><dt>Total</dt><dd>{money(r.total_usd, 2)}</dd><dt>Approved</dt><dd>{r.approved}</dd><dt>Valid until</dt><dd>{r.valid_until}</dd></dl></>)}
        {r && !r.valid && <div className="err">We could not confirm this quote. It may be altered, cancelled or not approved.</div>}
        <p style={{ marginTop: 16 }}><Link to="/">Go to Tideline</Link></p>
      </div>
    </div>
  )
}
