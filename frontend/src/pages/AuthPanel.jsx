import { useState } from 'react'
import { useNavigate, useLocation } from 'react-router-dom'
import { api } from '../api'
import { useAuth } from '../auth'
import { ErrorBox, Icon } from '../ui'
import PhoneInput, { phoneError } from '../components/PhoneInput'

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/
/** One self-contained sign-in / create-account card. The page shows one for clients and one for admins, side by side. */
export default function AuthPanel({ portal, highlight }) {
  const admin = portal === 'admin'
  const nav = useNavigate(); const { signIn } = useAuth(); const loc = useLocation(); const p = admin ? 'a' : 'c'
  const [mode, setMode] = useState('signin')   // signin | signup | forgot
  const [step, setStep] = useState('form')     // form | otp | newpw | pending
  const [f, setF] = useState({ email: '', password: '', name: '', company: '', phone: '', otp: '', newpw: '' })
  const [bad, setBad] = useState({}); const [err, setErr] = useState(''); const [info, setInfo] = useState(''); const [busy, setBusy] = useState(false)
  const set = (k) => (e) => { setF({ ...f, [k]: e.target.value }); if (bad[k]) setBad({ ...bad, [k]: '' }) }
  const reset = (m) => { setMode(m); setStep('form'); setErr(''); setInfo(''); setBad({}) }
  const go = async (fn) => { setErr(''); setInfo(''); setBusy(true); try { await fn() } catch (e) { if (e.status === 404 && mode === 'signin' && !admin) { reset('signup'); setInfo('No account found for this e-mail. Please register to continue.') } else setErr(e.message) } finally { setBusy(false) } }
  const done = (r) => { signIn(r.token, r.user); nav(r.user.role === 'admin' ? '/admin' : (loc.state?.from?.startsWith('/app') ? loc.state.from : '/app'), { replace: true }) }

  const validate = () => {
    const b = {}; const email = f.email.trim()
    if (!EMAIL_RE.test(email)) b.email = 'Enter a valid e-mail, like name@company.com.'
    if (mode === 'signup') {
      if (f.name.trim().length < 2) b.name = 'Please enter your name.'
      if (!admin && f.company.trim().length < 2) b.company = 'Please enter your company name.'
      const pe = phoneError(f.phone); if (pe) b.phone = pe
      if (f.password.length < 8 || !/[A-Za-z]/.test(f.password) || !/\d/.test(f.password)) b.password = 'Use at least 8 characters, with letters and numbers.'
    } else if (mode === 'signin' && !f.password) b.password = 'Please enter your password.'
    setBad(b); return !Object.keys(b).length
  }

  const submit = (e) => {
    e.preventDefault()
    if (step === 'form' && !validate()) return
    go(async () => {
      const email = f.email.trim().toLowerCase()
      if (step === 'form') {
        if (mode === 'signup') { const r = await api('/auth/signup', { method: 'POST', body: { email, password: f.password, name: f.name.trim(), company: f.company.trim(), phone: f.phone, portal } }); setInfo(r.message); setStep('otp') }
        else if (mode === 'signin') { const r = await api('/auth/login', { method: 'POST', body: { email, password: f.password, portal } }); setInfo(r.message); setStep('otp') }
        else { const r = await api('/auth/forgot', { method: 'POST', body: { email } }); setInfo(r.message); setStep('newpw') }
      } else if (step === 'otp') {
        const r = await api(mode === 'signup' ? '/auth/signup/verify' : '/auth/login/verify', { method: 'POST', body: { email, otp: f.otp.trim(), portal } })
        if (r.pending) { setStep('pending'); setInfo(r.message) } else done(r)
      } else {
        await api('/auth/reset', { method: 'POST', body: { email, otp: f.otp.trim(), new_password: f.newpw } })
        reset('signin'); setF({ ...f, password: '', otp: '', newpw: '' }); setInfo('Password changed. Please sign in.')
      }
    })
  }
  const resend = () => go(async () => { const r = await api('/auth/resend', { method: 'POST', body: { email: f.email.trim().toLowerCase(), purpose: mode === 'signup' ? 'signup' : mode === 'forgot' ? 'reset' : 'login' } }); setInfo(r.message) })
  const FieldErr = ({ k }) => bad[k] ? <div className="ferr" id={`${p}-${k}-e`} role="alert">{bad[k]}</div> : null
  const aria = (k) => ({ 'aria-invalid': bad[k] ? true : undefined, 'aria-describedby': bad[k] ? `${p}-${k}-e` : undefined })

  return (
    <section className={`authpanel card ${admin ? 'admin' : ''} ${highlight ? 'hl' : ''}`} aria-labelledby={`${p}-h`}>
      <div className="aphead"><span className="apico"><Icon name={admin ? 'shield' : 'user'} size={22} /></span>
        <div><div className="eyebrow" style={{ margin: 0 }}>{admin ? 'Tideline team' : 'Customers'}</div><h2 id={`${p}-h`}>{admin ? 'Admin' : 'Client'}</h2></div></div>
      <form onSubmit={submit} noValidate>
        {step === 'form' && mode !== 'forgot' && (
          <div className="tabs" role="tablist"><button type="button" role="tab" aria-selected={mode === 'signin'} className={mode === 'signin' ? 'on' : ''} onClick={() => reset('signin')}>Sign in</button>
            <button type="button" role="tab" aria-selected={mode === 'signup'} className={mode === 'signup' ? 'on' : ''} onClick={() => reset('signup')}>{admin ? 'Request access' : 'Create account'}</button></div>)}
        {mode === 'forgot' && step === 'form' && <h3 style={{ margin: '4px 0 12px' }}>Reset your password</h3>}
        <ErrorBox error={err} />{info && <div className="okmsg" role="status">{info}</div>}

        {step === 'pending' && <div className="pendingbox"><Icon name="check" size={26} /><b>Request sent</b><span>The main admin will review it. You will get an e-mail once you are approved.</span><button type="button" className="btn sm" onClick={() => reset('signin')}>Back to sign in</button></div>}

        {step === 'form' && (<>
          {mode === 'signup' && (<>
            <div className="field"><label htmlFor={`${p}n`}>Your name</label><input id={`${p}n`} value={f.name} onChange={set('name')} autoComplete="name" {...aria('name')} /><FieldErr k="name" /></div>
            {!admin && <div className="field"><label htmlFor={`${p}c`}>Company name</label><input id={`${p}c`} value={f.company} onChange={set('company')} autoComplete="organization" {...aria('company')} /><FieldErr k="company" /></div>}
            <div className="field"><label htmlFor={`${p}p`}>Phone number</label><PhoneInput id={`${p}p`} value={f.phone} onChange={(v) => { setF({ ...f, phone: v }); if (bad.phone) setBad({ ...bad, phone: '' }) }} invalid={!!bad.phone} describedBy={bad.phone ? `${p}-phone-e` : undefined} /><FieldErr k="phone" /></div></>)}
          <div className="field"><label htmlFor={`${p}e`}>E-mail</label><input id={`${p}e`} type="email" value={f.email} onChange={set('email')} autoComplete="email" placeholder="you@company.com" {...aria('email')} /><FieldErr k="email" /></div>
          {mode !== 'forgot' && <div className="field"><label htmlFor={`${p}pw`}>Password</label><input id={`${p}pw`} type="password" value={f.password} onChange={set('password')} autoComplete={mode === 'signup' ? 'new-password' : 'current-password'} {...aria('password')} /><FieldErr k="password" />
            {mode === 'signup' && !bad.password && <div className="hint">At least 8 characters, with letters and numbers.</div>}</div>}
          {admin && mode === 'signup' && <div className="hint" style={{ marginBottom: 10 }}>Admin accounts are approved by the main admin before you can sign in.</div>}
          <button className="btn primary lg" style={{ width: '100%' }} disabled={busy}>{busy ? 'Please wait...' : mode === 'signup' ? (admin ? 'Request admin access' : 'Create account and send code') : mode === 'forgot' ? 'Send reset code' : 'Continue'}</button>
          {mode === 'signin' && <p className="small center" style={{ marginTop: 12 }}><button type="button" className="btn sm ghost" onClick={() => reset('forgot')}>Forgot password?</button></p>}
          {mode === 'forgot' && <p className="small center" style={{ marginTop: 12 }}><button type="button" className="btn sm ghost" onClick={() => reset('signin')}>Back to sign in</button></p>}
        </>)}

        {(step === 'otp' || step === 'newpw') && (<>
          <p className="muted">Enter the 6-digit code we e-mailed to <b>{f.email}</b>.</p>
          <div className="field"><label htmlFor={`${p}o`}>6-digit code</label><input id={`${p}o`} className="otpin" inputMode="numeric" maxLength={6} value={f.otp} onChange={set('otp')} autoFocus autoComplete="one-time-code" /></div>
          {step === 'newpw' && <div className="field"><label htmlFor={`${p}np`}>New password</label><input id={`${p}np`} type="password" value={f.newpw} onChange={set('newpw')} autoComplete="new-password" /></div>}
          <button className="btn primary lg" style={{ width: '100%' }} disabled={busy || f.otp.length < 6}>{busy ? 'Checking...' : step === 'newpw' ? 'Save new password' : mode === 'signup' && admin ? 'Verify e-mail' : 'Verify and sign in'}</button>
          <p className="small center" style={{ marginTop: 12 }}><button type="button" className="btn sm ghost" onClick={resend} disabled={busy}>Send a new code</button> <button type="button" className="btn sm ghost" onClick={() => reset(mode)}>Change e-mail</button></p></>)}
      </form>
    </section>
  )
}
