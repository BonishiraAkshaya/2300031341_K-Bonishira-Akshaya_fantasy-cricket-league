/**
 * Match list (protected).
 *
 * Lists matches from the backend with a status filter. Each match offers
 * "View Match" (details + player selection), and for upcoming matches also
 * "Build Team" (manual) and "AI Recommend" (Phase 6 endpoint).
 */
import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'

import * as api from '../api'
import { normalizeError } from '../api/client'
import { EmptyState, ErrorState, Icon, Loading, StatusBadge } from '../components/ui'
import { formatDateTime } from '../utils/format'

const FILTERS = [
  { value: '', label: 'All' },
  { value: 'UPCOMING', label: 'Upcoming' },
  { value: 'COMPLETED', label: 'Completed' },
]

export default function MatchList() {
  const [status, setStatus] = useState('')
  const [matches, setMatches] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const load = async (nextStatus = status) => {
    setLoading(true)
    setError('')
    try {
      const data = await api.listMatches(nextStatus || undefined)
      setMatches(data)
    } catch (err) {
      setError(normalizeError(err))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    load(status)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [status])

  return (
    <div className="page">
      <header className="page__header">
        <div>
          <h1>Matches</h1>
          <p className="muted">Choose a match to view players, build a team or get an AI recommendation.</p>
        </div>
        <div className="segmented">
          {FILTERS.map((filter) => (
            <button
              key={filter.value || 'all'}
              type="button"
              className={`segmented__btn${status === filter.value ? ' segmented__btn--active' : ''}`}
              onClick={() => setStatus(filter.value)}
            >
              {filter.label}
            </button>
          ))}
        </div>
      </header>

      {loading && <Loading label="Loading matches..." />}
      {error && !loading && <ErrorState message={error} onRetry={() => load(status)} />}

      {!loading && !error && matches.length === 0 && (
        <EmptyState message="No matches found for this filter." />
      )}

      {!loading && !error && matches.length > 0 && (
        <div className="card-grid">
          {matches.map((match) => {
            const isUpcoming = match.status === 'UPCOMING'
            return (
              <article
                key={match.match_id}
                className={`match-card match-card--${String(match.status || '').toLowerCase()}`}
              >
                <div className="match-card__top">
                  <StatusBadge status={match.status} />
                  <span className="muted small">Match #{match.match_id}</span>
                </div>
                <h2 className="match-card__title">
                  {match.team_a} <span className="match-card__vs">vs</span> {match.team_b}
                </h2>
                <p className="muted small">
                  {formatDateTime(match.match_date)}
                  {match.venue ? ` · ${match.venue}` : ''}
                </p>
                <div className="match-card__actions">
                  <Link to={`/matches/${match.match_id}`} className="btn btn--ghost btn--sm">
                    View Match
                  </Link>
                  {isUpcoming && (
                    <>
                      <Link
                        to={`/matches/${match.match_id}/build`}
                        className="btn btn--primary btn--sm"
                      >
                        Build Team
                      </Link>
                      <Link
                        to={`/matches/${match.match_id}/recommend`}
                        className="btn btn--ai btn--sm"
                      >
                        <Icon name="sparkles" size={15} />
                        AI Recommend
                      </Link>
                    </>
                  )}
                </div>
              </article>
            )
          })}
        </div>
      )}
    </div>
  )
}
