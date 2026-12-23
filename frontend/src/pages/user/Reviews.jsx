import { useState } from 'react'
import { api } from '../../api'
import { Banner, useLoad, Spinner, ErrorBox, fdate } from '../../ui'
import { Stars, StarPicker } from '../../components/Stars'

const BLANK = { rating: 0, title: '', comment: '', quote_ref: '' }
export default function Reviews() {
  const { data, error, reload } = useLoad(() => api('/reviews'))
  const [f, setF] = useState(BLANK); const [editId, setEditId] = useState(null); const [err, setErr] = useState(''); const [ok, setOk] = useState(''); const [busy, setBusy] = useState(false)
  if (error) return <ErrorBox error={error} />
  if (!data) return <Spinner />
  const { summary, reviews, mine, my_quotes } = data
  const submit = async (e) => {
    e.preventDefault(); setErr(''); setOk('')
    if (!f.rating) return setErr('Please choose a star rating.')
    if (f.comment.trim().length < 10) return setErr('Please write at least 10 characters about your experience.')
    setBusy(true)
    try { await api(editId ? `/reviews/${editId}` : '/reviews', { method: editId ? 'PUT' : 'POST', body: f }); setOk(editId ? 'Review updated.' : 'Thank you! Your review is now visible to other customers.'); setF(BLANK); setEditId(null); reload() }
    catch (x) { setErr(x.message) } finally { setBusy(false) }
  }
  const edit = (r) => { setEditId(r.id); setF({ rating: r.rating, title: r.title || '', comment: r.comment, quote_ref: r.quote_ref || '' }); window.scrollTo({ top: 0, behavior: 'smooth' }) }
  const del = async (id) => { if (!window.confirm('Delete this review?')) return; try { await api(`/reviews/${id}`, { method: 'DELETE' }); reload() } catch (x) { setErr(x.message) } }
  const max = Math.max(1, ...Object.values(summary.distribution))
  return (
    <div>
      <Banner eyebrow="Reviews" title="What customers say" sub="Share your experience and read what other customers think of Tideline." />
      <div className="revtop">
        <div className="card revsum">
          <div className="avg">{summary.count ? summary.average.toFixed(1) : '-'}</div><Stars value={summary.average} size={20} /><div className="muted small">{summary.count} review{summary.count === 1 ? '' : 's'}</div>
          <div className="dist" aria-label="Rating breakdown">{[5, 4, 3, 2, 1].map((n) => <div key={n}><span>{n}</span><i><b style={{ width: `${(summary.distribution[n] / max) * 100}%` }} /></i><span>{summary.distribution[n]}</span></div>)}</div>
        </div>
        <form className="card revform" onSubmit={submit} noValidate>
          <div className="eyebrow">{editId ? 'Edit your review' : 'Write a review'}</div><h3 style={{ marginTop: 0 }}>How was your experience?</h3>
          <ErrorBox error={err} />{ok && <div className="okmsg" role="status">{ok}</div>}
          <StarPicker value={f.rating} onChange={(rating) => setF({ ...f, rating })} />
          <div className="field"><label htmlFor="rt">Title (optional)</label><input id="rt" maxLength={80} value={f.title} onChange={(e) => setF({ ...f, title: e.target.value })} placeholder="Short summary" /></div>
          <div className="field"><label htmlFor="rc">Your review</label><textarea id="rc" rows={4} maxLength={1000} value={f.comment} onChange={(e) => setF({ ...f, comment: e.target.value })} placeholder="What went well? What could be better?" /><div className="hint">{f.comment.length}/1000</div></div>
          {my_quotes.length > 0 && <div className="field"><label htmlFor="rq">About which quotation? (optional)</label><select id="rq" value={f.quote_ref} onChange={(e) => setF({ ...f, quote_ref: e.target.value })}><option value="">General review</option>{my_quotes.map((r) => <option key={r}>{r}</option>)}</select></div>}
          <div className="row"><button className="btn primary" disabled={busy}>{busy ? 'Saving...' : editId ? 'Save changes' : 'Post review'}</button>{editId && <button type="button" className="btn ghost" onClick={() => { setEditId(null); setF(BLANK) }}>Cancel</button>}</div>
        </form>
      </div>

      {mine.length > 0 && <div className="card" style={{ marginBottom: 18 }}><h3>Your reviews</h3><div className="revgrid">{mine.map((r) => (
        <article key={r.id} className="revcard"><div className="row between"><Stars value={r.rating} />{!r.visible && <span className="pill bad">Hidden by admin</span>}</div>
          {r.title && <b>{r.title}</b>}<p>{r.comment}</p>{r.admin_reply && <div className="revreply"><b>Tideline replied:</b> {r.admin_reply}</div>}
          <div className="row between"><span className="muted small">{fdate(r.created_at)}{r.quote_ref && ` · ${r.quote_ref}`}</span><span><button className="btn sm ghost" onClick={() => edit(r)}>Edit</button> <button className="btn sm ghost" onClick={() => del(r.id)}>Delete</button></span></div></article>))}</div></div>}

      <div className="card"><h3>All reviews</h3>
        {reviews.length === 0 ? <div className="empty">No reviews yet. Be the first to share your experience.</div> :
          <div className="revgrid">{reviews.map((r) => (
            <article key={r.id} className="revcard"><div className="row between"><Stars value={r.rating} />{r.mine && <span className="pill ok">You</span>}</div>
              {r.title && <b>{r.title}</b>}<p>{r.comment}</p>{r.reply && <div className="revreply"><b>Tideline replied:</b> {r.reply}</div>}
              <div className="muted small">{r.name}{r.company ? `, ${r.company}` : ''} · {fdate(r.created_at)}</div></article>))}</div>}
      </div>
    </div>)
}
