import { useState } from 'react'
import { api } from '../../api'
import { Banner, useLoad, Spinner, ErrorBox, fdate } from '../../ui'
import { Stars } from '../../components/Stars'

export default function ReviewsAdmin() {
  const { data, error, reload } = useLoad(() => api('/admin/reviews')); const [reply, setReply] = useState({}); const [err, setErr] = useState(''); const [filter, setFilter] = useState('all')
  if (error) return <ErrorBox error={error} />
  if (!data) return <Spinner />
  const act = async (fn) => { setErr(''); try { await fn(); reload() } catch (x) { setErr(x.message) } }
  const rows = data.reviews.filter((r) => filter === 'all' || (filter === 'hidden' ? !r.visible : filter === 'noreply' ? !r.admin_reply : r.rating <= 2))
  const s = data.summary
  return (
    <div>
      <Banner eyebrow="Reviews" title="Customer reviews" sub="Reply to customers, and hide a review that breaks the rules." />
      <ErrorBox error={err} />
      <div className="grid g4" style={{ marginBottom: 18 }}>
        <div className="card stat"><span className="l">Average rating</span><span className="v">{s.average || '-'}</span></div>
        <div className="card stat"><span className="l">Total reviews</span><span className="v">{s.total}</span></div>
        <div className="card stat"><span className="l">Visible</span><span className="v">{s.visible}</span></div>
        <div className="card stat"><span className="l">Hidden</span><span className="v">{s.hidden}</span></div>
      </div>
      <div className="card"><div className="row between" style={{ marginBottom: 12 }}><h3 style={{ margin: 0 }}>All reviews</h3>
        <div className="chips" role="group" aria-label="Filter">{[['all', 'All'], ['noreply', 'Needs a reply'], ['low', '1-2 stars'], ['hidden', 'Hidden']].map(([k, l]) => <button key={k} className={`chip ${filter === k ? 'on' : ''}`} onClick={() => setFilter(k)}>{l}</button>)}</div></div>
        {rows.length === 0 ? <div className="empty">No reviews here.</div> : <div className="revgrid">{rows.map((r) => (
          <article key={r.id} className={`revcard ${r.visible ? '' : 'dim'}`}>
            <div className="row between"><Stars value={r.rating} />{!r.visible && <span className="pill bad">Hidden</span>}</div>
            {r.title && <b>{r.title}</b>}<p>{r.comment}</p>
            <div className="muted small">{r.name}{r.company ? `, ${r.company}` : ''} · {r.user_email} · {fdate(r.created_at)}{r.quote_ref && ` · ${r.quote_ref}`}</div>
            {r.admin_reply && <div className="revreply"><b>Your reply:</b> {r.admin_reply}</div>}
            <div className="field" style={{ margin: '10px 0 6px' }}><label htmlFor={`rp${r.id}`} className="sr">Reply</label><textarea id={`rp${r.id}`} rows={2} maxLength={500} placeholder="Write a reply to the customer" value={reply[r.id] ?? ''} onChange={(e) => setReply({ ...reply, [r.id]: e.target.value })} /></div>
            <div className="row"><button className="btn sm primary" disabled={!(reply[r.id] || '').trim()} onClick={() => act(async () => { await api(`/admin/reviews/${r.id}/reply`, { method: 'POST', body: { text: reply[r.id] } }); setReply({ ...reply, [r.id]: '' }) })}>Send reply</button>
              <button className="btn sm ghost" onClick={() => act(() => api(`/admin/reviews/${r.id}/visibility`, { method: 'POST' }))}>{r.visible ? 'Hide' : 'Show again'}</button></div>
          </article>))}</div>}
      </div>
    </div>)
}
