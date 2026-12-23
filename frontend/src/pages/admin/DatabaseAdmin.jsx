import { useState } from 'react'
import { api, download } from '../../api'
import { useAuth } from '../../auth'
import { Banner, Icon, useLoad, Spinner, ErrorBox, ftime } from '../../ui'

const show = (v, kind) => {
  if (v === null || v === undefined || v === '') return <span className="muted">-</span>
  if (kind === 'bool') return v ? 'Yes' : 'No'
  const s = String(v); return s.length > 48 ? <span title={s}>{s.slice(0, 48)}...</span> : s
}
const isTime = (n) => /(_at|^at)$/.test(n)

function Field({ c, value, onChange, adding }) {
  const id = `f-${c.name}`; const label = c.kind === 'password' ? (adding ? 'password' : 'new password (leave empty to keep)') : c.name
  const disabled = !adding && !c.edit
  let input
  if (c.kind === 'bool') input = <select id={id} value={value} onChange={(e) => onChange(e.target.value)} disabled={disabled}><option value="">-</option><option value="1">Yes</option><option value="0">No</option></select>
  else if (c.choices) input = <select id={id} value={value} onChange={(e) => onChange(e.target.value)} disabled={disabled}><option value="">-</option>{c.choices.map((o) => <option key={o}>{o}</option>)}</select>
  else if (c.kind === 'long' || c.kind === 'json') input = <textarea id={id} rows={c.kind === 'json' ? 5 : 3} value={value} onChange={(e) => onChange(e.target.value)} disabled={disabled} style={c.kind === 'json' ? { fontFamily: 'monospace', fontSize: '.85rem' } : undefined} />
  else input = <input id={id} type={c.kind === 'password' ? 'password' : 'text'} autoComplete="off" inputMode={c.kind === 'int' ? 'numeric' : c.kind === 'float' ? 'decimal' : undefined} value={value} onChange={(e) => onChange(e.target.value)} disabled={disabled} placeholder={c.auto ? 'automatic' : ''} />
  return <div className="field" style={{ margin: 0, gridColumn: c.kind === 'json' || c.kind === 'long' ? '1 / -1' : undefined }}><label htmlFor={id}>{label}{c.required ? ' *' : ''}</label>{input}</div>
}

export default function DatabaseAdmin() {
  const { user } = useAuth()
  const tables = useLoad(() => api('/admin/db/tables'))
  const [src, setSrc] = useState('users'); const [page, setPage] = useState(1); const [search, setSearch] = useState(''); const [applied, setApplied] = useState('')
  const rows = useLoad(() => api(`/admin/db/${src}?page=${page}&search=${encodeURIComponent(applied)}`), [src, page, applied])
  const [edit, setEdit] = useState(null)   // { key: null | value, values: {} }
  const [err, setErr] = useState(''); const [ok, setOk] = useState(''); const [busy, setBusy] = useState(false)
  const d = rows.data

  const pick = (n) => { setSrc(n); setPage(1); setSearch(''); setApplied(''); setEdit(null); setErr(''); setOk('') }
  const startAdd = () => { setErr(''); setOk(''); setEdit({ key: null, values: Object.fromEntries(d.columns.filter((c) => !c.auto).map((c) => [c.name, ''])) }) }
  const startEdit = (r) => { setErr(''); setOk(''); setEdit({ key: r[d.pk], values: Object.fromEntries(d.columns.map((c) => [c.name, r[c.name] === null || r[c.name] === undefined ? '' : String(r[c.name])])) }) }
  const save = async () => {
    setErr(''); setOk(''); setBusy(true)
    try {
      const adding = edit.key === null
      const values = Object.fromEntries(Object.entries(edit.values).filter(([n]) => { const c = d.columns.find((x) => x.name === n); return adding ? !c.auto : c.edit }))
      const r = await api(adding ? `/admin/db/${src}` : `/admin/db/${src}/${encodeURIComponent(edit.key)}`, { method: adding ? 'POST' : 'PUT', body: { values } })
      setOk(adding ? 'Row added.' : r.note === 'No changes.' ? 'Nothing was changed.' : 'Changes saved.'); setEdit(null); rows.reload(); tables.reload()
    } catch (x) { setErr(x.message) } finally { setBusy(false) }
  }
  const del = async (r) => {
    const k = r[d.pk]
    if (!window.confirm(`Delete ${d.pk} ${k} from ${d.label}? This cannot be undone.${d.warn ? '\n\n' + d.warn : ''}`)) return
    setErr(''); setOk('')
    try { await api(`/admin/db/${src}/${encodeURIComponent(k)}`, { method: 'DELETE' }); setOk('Row deleted.'); rows.reload(); tables.reload() } catch (x) { setErr(x.message) }
  }
  const groups = tables.data ? [...new Set(tables.data.map((t) => t.group))] : []

  return (
    <div>
      <Banner title="Database" sub="Browse, add, edit and delete data across the whole system. Every change is checked and written to the change log." />
      <div className="card" style={{ marginBottom: 18 }}>
        {!tables.data ? <Spinner /> : <div className="col">
          {groups.map((g) => <div key={g}><div className="eyebrow" style={{ marginBottom: 6 }}>{g}</div><div className="row" style={{ gap: 8 }}>
            {tables.data.filter((t) => t.group === g).map((t) => <button key={t.name} className={`btn sm ${src === t.name ? 'primary' : 'ghost'}`} onClick={() => pick(t.name)}>{t.label.replace(/ \(.*\)/, '')} <span className="badge b2" style={{ margin: '0 0 0 6px' }}>{t.rows.toLocaleString()}</span></button>)}
          </div></div>)}
          <div className="row">
            <button className="btn sm" onClick={() => download('/admin/db/' + src + '/export.csv', `tideline-${src}.csv`).catch((x) => setErr(x.message))}><Icon name="download" size={16} />Export this table (CSV)</button>
            {user.is_main_admin && <button className="btn sm" onClick={() => download('/admin/db/backup', 'tideline-backup.zip').catch((x) => setErr(x.message))}><Icon name="db" size={16} />Download full backup (zip)</button>}
          </div>
        </div>}
      </div>

      <ErrorBox error={err || rows.error} />{ok && <div className="okmsg" role="status">{ok}</div>}
      {!d ? <Spinner /> : <div className="card">
        <div className="row between" style={{ marginBottom: 10 }}>
          <div><h3 style={{ margin: 0 }}>{d.label}</h3><p className="muted small" style={{ margin: '4px 0 0' }}>{d.about}</p></div>
          {d.can_add && <button className="btn primary" onClick={startAdd}><Icon name="plus" size={16} />Add row</button>}
        </div>
        <form className="row" style={{ marginBottom: 12 }} onSubmit={(e) => { e.preventDefault(); setPage(1); setApplied(search) }}>
          <input aria-label="Search this table" placeholder="Search any column..." value={search} onChange={(e) => setSearch(e.target.value)} style={{ maxWidth: 320 }} />
          <button className="btn sm">Search</button>{applied && <button type="button" className="btn sm ghost" onClick={() => { setSearch(''); setApplied(''); setPage(1) }}>Clear</button>}
          <span className="muted small">{d.total.toLocaleString()} row{d.total === 1 ? '' : 's'}</span>
        </form>

        {edit && <div className="card dbform-card" style={{ marginBottom: 14, borderColor: 'var(--primary)' }}>
          <h4 style={{ marginTop: 0 }}>{edit.key === null ? 'Add a row' : `Edit ${d.pk} ${edit.key}`}</h4>
          <div className="dbform">{d.columns.filter((c) => edit.key === null ? !c.auto : true).map((c) => <Field key={c.name} c={c} adding={edit.key === null} value={edit.values[c.name] ?? ''} onChange={(v) => setEdit({ ...edit, values: { ...edit.values, [c.name]: v } })} />)}</div>
          <div className="row" style={{ marginTop: 12 }}><button className="btn primary" disabled={busy} onClick={save}>{busy ? 'Saving...' : 'Save'}</button><button className="btn ghost" onClick={() => setEdit(null)}>Cancel</button></div>
        </div>}

        {d.rows.length === 0 ? <div className="empty">No rows{applied ? ' match your search' : ' yet'}.</div> :
          <div className="tablewrap"><table><thead><tr>{d.columns.filter((c) => !c.virtual).map((c) => <th key={c.name}>{c.name}</th>)}{!d.readonly && <th></th>}</tr></thead>
            <tbody>{d.rows.map((r) => <tr key={r[d.pk]}>
              {d.columns.filter((c) => !c.virtual).map((c) => <td key={c.name} className={isTime(c.name) ? 'nowrap' : ''}>{isTime(c.name) && r[c.name] ? ftime(r[c.name]) : show(r[c.name], c.kind)}</td>)}
              {!d.readonly && <td style={{ whiteSpace: 'nowrap' }}><button className="btn sm" onClick={() => startEdit(r)} aria-label={`Edit ${r[d.pk]}`}><Icon name="edit" size={14} />Edit</button> <button className="btn sm ghost" onClick={() => del(r)} aria-label={`Delete ${r[d.pk]}`}><Icon name="trash" size={14} />Delete</button></td>}
            </tr>)}</tbody></table></div>}
        {d.pages > 1 && <div className="row" style={{ marginTop: 12, justifyContent: 'center' }}>
          <button className="btn sm" disabled={page <= 1} onClick={() => setPage(page - 1)}>Previous</button><span className="muted small">Page {d.page} of {d.pages}</span><button className="btn sm" disabled={page >= d.pages} onClick={() => setPage(page + 1)}>Next</button></div>}
      </div>}
    </div>
  )
}
