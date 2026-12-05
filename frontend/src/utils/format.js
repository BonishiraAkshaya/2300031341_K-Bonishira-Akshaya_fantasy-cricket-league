/**
 * Tiny formatting helpers used across pages. Kept in one place so date and
 * credit formatting stay consistent (no business logic here).
 */

export function formatDateTime(value) {
  if (!value) return '—'
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return String(value)
  return date.toLocaleString(undefined, {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  })
}

/**
 * Fantasy credits -- the app's in-game budget/player-price unit. Rendered as a
 * plain number followed by the "Credits" label, e.g. `9 Credits`.
 */
export function formatCredits(value) {
  const number = Number(value)
  if (Number.isNaN(number)) return '0 Credits'
  return `${number.toFixed(2).replace(/\.00$/, '')} Credits`
}

export function formatNumber(value, digits = 2) {
  const number = Number(value)
  if (Number.isNaN(number)) return '0'
  return number.toFixed(digits).replace(/\.00$/, '')
}
