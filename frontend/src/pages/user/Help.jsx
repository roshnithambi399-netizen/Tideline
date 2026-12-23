import { Banner } from '../../ui'
const FAQ = [
  ['How do I get a quote?', 'Press New quote, fill in the trip, compare the routes, choose one, tick your documents and submit. It takes about two minutes.'],
  ['What is a "stop"?', 'A stop (transshipment) is where your container moves from one ship to another at a hub port. More stops can mean more waiting.'],
  ['What does "Best overall" mean?', 'We score every route on speed (40%), distance (25%) and stops (35%). The top score is Best overall. You can still pick any route.'],
  ['What is a Green Offset?', 'An optional extra that pays to remove the same CO2 your shipment creates. It is priced per tonne of CO2 and shown on its own line.'],
  ['Why is a route marked Restricted?', 'Customs rules do not allow that cargo on that route. Choose another route or contact us.'],
  ['What do the statuses mean?', 'Waiting for review: we have it. Under review: our team is looking at it. Approved or Rejected: decision made, and we e-mail you.'],
  ['How long is an approved quote valid?', 'Usually 7 days. The date is on your quote and PDF.'],
  ['Are the map lanes and port busy-ness real-time?', 'No. They are estimates to help you compare routes, and the app says so wherever they appear.'],
]
export default function Help() {
  return (<div><Banner title="Help" sub="Short answers in plain words. You can also use the Ask Tideline button at the bottom right." />
    <div className="col" style={{ maxWidth: 800 }}>{FAQ.map(([q, a]) => <details key={q}><summary>{q}</summary><p style={{ margin: 0 }}>{a}</p></details>)}</div></div>)
}
