
export const COUNTRIES = [['+91', 'India'], ['+1', 'USA / Canada'], ['+44', 'United Kingdom'], ['+971', 'UAE'], ['+65', 'Singapore'], ['+61', 'Australia'], ['+49', 'Germany'], ['+33', 'France'], ['+31', 'Netherlands'], ['+32', 'Belgium'],
  ['+34', 'Spain'], ['+39', 'Italy'], ['+81', 'Japan'], ['+82', 'South Korea'], ['+86', 'China'], ['+852', 'Hong Kong'], ['+60', 'Malaysia'], ['+62', 'Indonesia'], ['+66', 'Thailand'], ['+84', 'Vietnam'],
  ['+94', 'Sri Lanka'], ['+880', 'Bangladesh'], ['+92', 'Pakistan'], ['+966', 'Saudi Arabia'], ['+974', 'Qatar'], ['+27', 'South Africa'], ['+254', 'Kenya'], ['+234', 'Nigeria'], ['+55', 'Brazil'], ['+52', 'Mexico']]

const SORTED = [...COUNTRIES].sort((a, b) => b[0].length - a[0].length)
export function splitPhone(v) {
  const s = (v || '').replace(/\s/g, '')
  const m = SORTED.find(([c]) => s.startsWith(c))
  return m ? [m[0], s.slice(m[0].length)] : ['+91', s.replace(/^\+/, '')]
}
/** Returns an error message for a full phone value like "+91 9876543210", or '' when it looks fine. */
export function phoneError(v) {
  const [cc, num] = splitPhone(v)
  if (!num) return 'Please enter your phone number.'
  if (!/^\d+$/.test(num)) return 'Use digits only (no letters or symbols).'
  if (cc === '+91' && !/^[6-9]\d{9}$/.test(num)) return 'An Indian mobile number has 10 digits and starts with 6, 7, 8 or 9.'
  if (cc === '+1' && num.length !== 10) return 'A US or Canadian number has 10 digits.'
  if (num.length < 6) return 'That number is too short.'
  if (num.length > 13) return 'That number is too long.'
  if (/^(\d)\1+$/.test(num)) return 'Please enter a real phone number.'
  return ''
}

export default function PhoneInput({ id, value, onChange, invalid, describedBy }) {
  const [cc, num] = splitPhone(value)
  const emit = (c, n) => onChange(n ? `${c} ${n}` : '')
  return (
    <div className="phonein">
      <select aria-label="Country code" value={cc} onChange={(e) => emit(e.target.value, num)}>
        {COUNTRIES.map(([c, n]) => <option key={c + n} value={c}>{c} {n}</option>)}
      </select>
      <input id={id} type="tel" inputMode="numeric" autoComplete="tel-national" placeholder="Phone number" value={num} aria-invalid={invalid || undefined} aria-describedby={describedBy}
        onChange={(e) => emit(cc, e.target.value.replace(/[^\d]/g, '').slice(0, 13))} />
    </div>
  )
}
