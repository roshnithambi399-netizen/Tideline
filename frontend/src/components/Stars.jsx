import { Icon } from '../ui'

export function Stars({ value, size = 16 }) {
  return (
    <span className="stars" role="img" aria-label={`${value} out of 5 stars`}>
      {[1, 2, 3, 4, 5].map((i) => <span key={i} className={i <= Math.round(value) ? 'on' : ''}><Icon name="star" size={size} /></span>)}
    </span>
  )
}

/** Accessible star picker: a radio group, usable with the keyboard. */
export function StarPicker({ value, onChange }) {
  return (
    <div className="starpick" role="radiogroup" aria-label="Your rating">
      {[1, 2, 3, 4, 5].map((i) => (
        <button type="button" key={i} role="radio" aria-checked={value === i} aria-label={`${i} star${i > 1 ? 's' : ''}`} className={i <= value ? 'on' : ''} onClick={() => onChange(i)}><Icon name="star" size={30} /></button>
      ))}
      <span className="muted small">{['Choose a rating', 'Poor', 'Fair', 'Good', 'Very good', 'Excellent'][value]}</span>
    </div>
  )
}
