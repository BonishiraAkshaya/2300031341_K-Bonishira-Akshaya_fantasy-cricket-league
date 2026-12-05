/**
 * Small, reusable presentational pieces shared across pages.
 *
 * This file is presentation-only: it holds the loading spinner, error/empty
 * states, an inline alert, coloured badges, a tiny inline icon set and a few
 * layout helpers (stat cards, avatars, risk/confidence meters, rank medals and
 * skeletons). Keeping them here avoids repeating markup on every page.
 *
 * Nothing here contains business logic or talks to the API.
 */

/* --- Inline icon set (no icon library / no dependency) -------------------- */
const ICON_PATHS = {
  home: 'M3 10.5 12 3l9 7.5M5 9.5V21h5v-6h4v6h5V9.5',
  calendar:
    'M8 4v3M16 4v3M3.5 9h17M5 6h14a1.5 1.5 0 0 1 1.5 1.5v11A1.5 1.5 0 0 1 19 20H5a1.5 1.5 0 0 1-1.5-1.5v-11A1.5 1.5 0 0 1 5 6Z',
  calendarCheck:
    'M8 4v3M16 4v3M3.5 9h17M5 6h14a1.5 1.5 0 0 1 1.5 1.5v11A1.5 1.5 0 0 1 19 20H5a1.5 1.5 0 0 1-1.5-1.5v-11A1.5 1.5 0 0 1 5 6ZM9 15l2 2 3.5-4',
  users:
    'M16 19v-1.5a3.5 3.5 0 0 0-3.5-3.5h-5A3.5 3.5 0 0 0 4 17.5V19M10 11.5a3.5 3.5 0 1 0 0-7 3.5 3.5 0 0 0 0 7ZM20 19v-1.5a3.5 3.5 0 0 0-2.6-3.4M15.5 4.6a3.5 3.5 0 0 1 0 6.8',
  trophy:
    'M8 21h8M12 17v4M7 4h10v4a5 5 0 0 1-10 0V4ZM7 6H4.5a2.5 2.5 0 0 0 0 5H7M17 6h2.5a2.5 2.5 0 0 1 0 5H17',
  sparkles:
    'M12 3l1.6 4.4L18 9l-4.4 1.6L12 15l-1.6-4.4L6 9l4.4-1.6L12 3ZM19 14l.8 2.2L22 17l-2.2.8L19 20l-.8-2.2L16 17l2.2-.8L19 14Z',
  logout: 'M15 4h3a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2h-3M10 17l-5-5 5-5M15 12H5',
  search: 'M11 18a7 7 0 1 0 0-14 7 7 0 0 0 0 14ZM20 20l-3.2-3.2',
  chart: 'M4 20V10M10 20V4M16 20v-7M22 20H2',
  bolt: 'M13 2 4 14h6l-1 8 9-12h-6l1-8Z',
  shield: 'M12 3 5 6v5c0 4.3 3 8 7 10 4-2 7-5.7 7-10V6l-7-3Z',
  wallet: 'M3.5 7.5h13A2.5 2.5 0 0 1 19 10v6a2.5 2.5 0 0 1-2.5 2.5h-13A1.5 1.5 0 0 1 2 17V9a1.5 1.5 0 0 1 1.5-1.5ZM17 12.5h2',
  target:
    'M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18ZM12 15a3 3 0 1 0 0-6 3 3 0 0 0 0 6Z',
  player: 'M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8ZM5 20a7 7 0 0 1 14 0',
  check: 'M20 6 9 17l-5-5',
  close: 'M6 6l12 12M18 6 6 18',
  plus: 'M12 5v14M5 12h14',
  arrowLeft: 'M19 12H5M12 19l-7-7 7-7',
  info: 'M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18ZM12 11v5M12 8h.01',
  alert: 'M12 9v4M12 17h.01M10.3 4.3 2.7 18a1.6 1.6 0 0 0 1.4 2.4h15.8a1.6 1.6 0 0 0 1.4-2.4L13.7 4.3a1.6 1.6 0 0 0-2.8 0Z',
}

export function Icon({ name, size = 18, className = '' }) {
  const d = ICON_PATHS[name]
  if (!d) return null
  return (
    <svg
      className={className}
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.8"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      <path d={d} />
    </svg>
  )
}

/* --- States --------------------------------------------------------------- */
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
      <span className="stat-card__icon" style={{ background: 'rgba(239,68,68,.16)', color: '#fca5a5' }}>
        <Icon name="alert" size={18} />
      </span>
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
    <div className="state-box">
      <p>{message}</p>
      {action}
    </div>
  )
}

export function Alert({ type = 'info', children }) {
  if (!children) return null
  return (
    <div className={`alert alert--${type}`} role="alert">
      {children}
    </div>
  )
}

/* --- Badges & tags -------------------------------------------------------- */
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

/* --- Layout helpers ------------------------------------------------------- */
export function StatCard({ icon, value, label, tone = '', valueClassName = '' }) {
  return (
    <div className={`stat-card${tone ? ` stat-card--${tone}` : ''}`}>
      {icon && (
        <span className="stat-card__icon">
          <Icon name={icon} size={18} />
        </span>
      )}
      <span className={`stat-card__value${valueClassName ? ` ${valueClassName}` : ''}`}>{value}</span>
      <span className="stat-card__label">{label}</span>
    </div>
  )
}

function initials(name) {
  const parts = String(name || '').trim().split(/\s+/).filter(Boolean)
  if (parts.length === 0) return '?'
  if (parts.length === 1) return parts[0].slice(0, 2)
  return parts[0][0] + parts[parts.length - 1][0]
}

export function Avatar({ name, size = 'md', title }) {
  const sizeClass = size === 'sm' ? ' avatar--sm' : size === 'lg' ? ' avatar--lg' : ''
  return (
    <span className={`avatar${sizeClass}`} title={title || name}>
      {initials(name)}
    </span>
  )
}

export function AIBadge({ children }) {
  return (
    <span className="ai-badge">
      <Icon name="sparkles" size={14} />
      {children}
    </span>
  )
}

const RISK_WIDTH = { low: 34, medium: 67, high: 100 }

export function RiskMeter({ level }) {
  const value = String(level || '').toLowerCase()
  const key = value === 'medium' || value === 'high' ? value : 'low'
  const width = RISK_WIDTH[key]
  return (
    <div className="risk-meter" role="presentation">
      <div className={`risk-meter__fill risk-meter__fill--${key}`} style={{ width: `${width}%` }} />
    </div>
  )
}

export function ConfidenceMeter({ value }) {
  const num = Number(value)
  const pct = Number.isNaN(num) ? 0 : num <= 1 ? num * 100 : num
  const clamped = Math.max(0, Math.min(100, pct))
  return (
    <div className="progress" role="presentation">
      <div className="progress__fill" style={{ width: `${clamped}%` }} />
    </div>
  )
}

export function RankMedal({ rank }) {
  const n = Number(rank)
  const mod = n >= 1 && n <= 3 ? ` rank-medal--${n}` : ''
  return <span className={`rank-medal${mod}`}>{rank}</span>
}

export function Skeleton({ lines = 3 }) {
  return (
    <div aria-hidden="true">
      <div className="skeleton skeleton-line skeleton-line--lg" />
      {Array.from({ length: lines }).map((_, i) => (
        <div key={i} className="skeleton skeleton-line" style={{ width: `${92 - i * 12}%` }} />
      ))}
    </div>
  )
}
