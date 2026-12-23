import { useState, useRef, useEffect } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import { api } from '../api'
import { Icon } from '../ui'

// The wizard writes a short summary of what is on screen here, so Gemini can answer about the real data.
export const chatContext = { screen: '', summary: {} }

const CHIPS = {
  new: ['Why is the best route ranked first?', 'How can I reduce my shipment\'s CO2?', 'What documents am I missing for this cargo?'],
  quotes: ['What does "Under review" mean?', 'How long is an approved quote valid?'],
  track: ['What do the shipment stages mean?'],
  weather: ['Is it safe to ship in rough seas?'],
  home: ['How do I get a quote?', 'What is a Green Offset?', 'What is transshipment?'],
}
export default function Chatbot() {
  const [open, setOpen] = useState(false); const [msgs, setMsgs] = useState([{ role: 'assistant', text: 'Hi! I am the Tideline assistant. Ask me about routes, prices, CO2 or customs. You can also type a quote, e.g. "Quote 15 containers of Automotive from Mumbai to Hamburg".' }])
  const [text, setText] = useState(''); const [busy, setBusy] = useState(false); const end = useRef(null); const loc = useLocation(); const nav = useNavigate()
  useEffect(() => { end.current?.scrollIntoView({ behavior: 'smooth' }) }, [msgs, open])
  const screen = loc.pathname.includes('/new') ? 'new' : loc.pathname.includes('/quotes') ? 'quotes' : loc.pathname.includes('track') ? 'track' : loc.pathname.includes('weather') ? 'weather' : 'home'
  const quoteId = Number(loc.pathname.match(/\/quotes\/(\d+)/)?.[1]) || null
  const baseChips = [...(chatContext.summary?.bestRoute && screen === 'new' ? [`Why is ${chatContext.summary.bestRoute} ranked #1 over ${chatContext.summary.second || 'the others'}?`] : []), ...CHIPS[screen].filter((c) => !(screen === 'new' && c.startsWith('Why is the best')) || !chatContext.summary?.bestRoute)]
  const chips = [...(quoteId ? ['Tell me everything about this quote'] : chatContext.current?.selected ? ['Summarise my current quote'] : []), ...baseChips, 'What is Tideline?']
  const isQuoteRequest = (t) => /^\s*(quote|get me a quote|price)\b/i.test(t) || (/\bfrom\b.+\bto\b/i.test(t) && /\d+\s*(x\s*)?(containers?|teu)/i.test(t))
  const send = async (t) => {
    t = (t ?? text).trim(); if (!t || busy) return
    setText(''); setMsgs((m) => [...m, { role: 'user', text: t }]); setBusy(true)
    try {
      if (isQuoteRequest(t)) {
        const r = await api('/chat/quote', { method: 'POST', body: { text: t } }); const f = r.fields
        const missing = ['origin', 'destination', 'cargo', 'containers'].filter((k) => !f[k])
        if (missing.length) setMsgs((m) => [...m, { role: 'assistant', text: `I understood part of that, but I could not find: ${missing.join(', ')}. Please add it and try again.` }])
        else { setMsgs((m) => [...m, { role: 'assistant', text: `Got it: ${f.containers} x ${f.cargo} from ${f.origin} to ${f.destination}${f.green_offset ? ' with Green Offset' : ''}. I filled in the quote form for you.` }]); nav('/app/new', { state: { prefill: f } }); setOpen(false) }
      } else {
        const r = await api('/chat', { method: 'POST', body: { message: t, history: msgs.slice(-8), context: { screen, ...(quoteId ? { quote_id: quoteId } : screen === 'new' ? { ...chatContext.summary, current: chatContext.current } : {}) } } })
        setMsgs((m) => [...m, { role: 'assistant', text: r.reply }])
      }
    } catch (e) { setMsgs((m) => [...m, { role: 'assistant', text: e.message }]) } finally { setBusy(false) }
  }
  if (!open) return <button className="btn primary chat-fab" onClick={() => setOpen(true)} aria-label="Open the Tideline assistant"><Icon name="sparkle" />Ask Tideline</button>
  return (
    <section className="chat" aria-label="Tideline assistant">
      <header><span><Icon name="sparkle" size={18} /> Tideline Assistant <small style={{ opacity: .7, fontWeight: 500 }}>· Gemini</small></span><button className="iconbtn" style={{ width: 32, height: 32, background: 'transparent', color: '#fff', borderColor: 'rgba(255,255,255,.3)' }} onClick={() => setOpen(false)} aria-label="Close assistant"><Icon name="x" size={16} /></button></header>
      <div className="msgs" aria-live="polite">{msgs.map((m, i) => <div key={i} className={`msg ${m.role === 'user' ? 'u' : 'a'}`}>{m.text}</div>)}{busy && <div className="msg a muted">Thinking...</div>}<div ref={end} /></div>
      <div className="chips">{chips.map((c) => <button key={c} className="chip" onClick={() => send(c)}>{c}</button>)}</div>
      <form onSubmit={(e) => { e.preventDefault(); send() }}><input value={text} onChange={(e) => setText(e.target.value)} placeholder="Ask a question or type a quote..." aria-label="Message" maxLength={500} /><button className="btn primary" disabled={busy || !text.trim()} aria-label="Send"><Icon name="send" size={18} /></button></form>
    </section>
  )
}
