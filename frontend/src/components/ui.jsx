/**
 * Small, reusable presentational pieces shared across pages:
 * loading spinner, error/empty states, an inline alert and coloured badges.
 * Keeping them here avoids repeating markup on every page.
 */

export function Loading({ label = 'Loading...' }) {
  return (
    <div className="state-box" role="status" aria-live="polite">
      <span className="spinner" aria-hidden="true" />
      <p>{label}</p>
    </div>
  )
}

export function ErrorState({ message, onRetry }) {
  return (
    <div className="state-box state-box--error" role="alert">
      <p>{message || 'Something went wrong.'}</p>
      {onRetry && (
        <button type="button" className="btn btn--ghost" onClick={onRetry}>
          Try again
        </button>
      )}
    </div>
  )
}

export function EmptyState({ message, action }) {
  return (
    <div className="state-box state-box--empty">
      <p>{message}</p>
      {action}
    </div>
  )
}

export function Alert({ type = 'info', children }) {
  if (!children) return null
  return <div className={`alert alert--${type}`} role="alert">{children}</div>
}

export function RiskBadge({ level }) {
  if (!level) return <span className="badge badge--muted">n/a</span>
  const value = String(level).toUpperCase()
  return <span className={`badge badge--risk-${value.toLowerCase()}`}>{value}</span>
}

export function StatusBadge({ status }) {
  const value = String(status || '').toUpperCase()
  return <span className={`badge badge--status-${value.toLowerCase()}`}>{value}</span>
}

export function RoleTag({ role }) {
  return <span className="tag">{role}</span>
}
