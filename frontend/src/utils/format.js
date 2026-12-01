/**
 * Tiny formatting helpers used across pages. Kept in one place so date and
 * currency formatting stay consistent (no business logic here).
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

export function formatCurrency(value) {
  const number = Number(value)
  if (Number.isNaN(number)) return '₹0'
  return `₹${number.toFixed(2).replace(/\.00$/, '')}`
}

export function formatNumber(value, digits = 2) {
  const number = Number(value)
  if (Number.isNaN(number)) return '0'
  return number.toFixed(digits).replace(/\.00$/, '')
}
