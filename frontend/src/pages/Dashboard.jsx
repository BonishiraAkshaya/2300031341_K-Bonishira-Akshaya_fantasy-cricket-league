/**
 * Dashboard (protected).
 *
 * A simple landing page: welcome text, the next matches, the user's saved
 * teams and quick links to the AI recommendation and the leaderboard.
 * No charts or invented data.
 */
import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'

import * as api from '../api'
import { normalizeError } from '../api/client'
import { useAuth } from '../auth/AuthContext'
import { Alert, EmptyState, ErrorState, Loading, StatusBadge } from '../components/ui'
import { formatDateTime } from '../utils/format'

export default function Dashboard() {
  const { user } = useAuth()
  const [matches, setMatches] = useState([])
  const [teams, setTeams] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const load = async () => {
    setLoading(true)
    setError('')
    try {
      const [matchData, teamData] = await Promise.all([
        api.listMatches(),
        api.listMyTeams(),
      ])
      setMatches(matchData)
      setTeams(teamData)
    } catch (err) {
      setError(normalizeError(err))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    load()
  }, [])

  if (loading) return <Loading label="Loading your dashboard..." />
  if (error) return <ErrorState message={error} onRetry={load} />

  const upcoming = matches.filter((m) => m.status === 'UPCOMING').slice(0, 4)

  return (
    <div className="page">
      <header className="page__header">
        <div>
          <h1>Welcome back, {user?.name || 'Player'} 👋</h1>
          <p className="muted">
            Your decision-support hub for fantasy cricket teams.
          </p>
        </div>
      </header>

      <div className="stat-row">
        <div className="stat-card">
          <span className="stat-card__value">{matches.length}</span>
          <span className="stat-card__label">Matches</span>
        </div>
        <div className="stat-card">
          <span className="stat-card__value">{upcoming.length}</span>
          <span className="stat-card__label">Upcoming</span>
        </div>
        <div className="stat-card">
          <span className="stat-card__value">{teams.length}</span>
          <span className="stat-card__label">My Teams</span>
        </div>
      </div>

      <div className="grid grid--2">
        <section className="card">
          <div className="card__header">
            <h2>Upcoming matches</h2>
            <Link to="/matches" className="btn btn--ghost btn--sm">View all</Link>
          </div>
          {upcoming.length === 0 ? (
            <EmptyState message="No upcoming matches right now." />
          ) : (
            <ul className="list">
              {upcoming.map((match) => (
                <li key={match.match_id} className="list__item">
                  <div>
                    <strong>{match.team_a} vs {match.team_b}</strong>
                    <div className="muted small">{formatDateTime(match.match_date)}</div>
                  </div>
                  <div className="list__actions">
                    <StatusBadge status={match.status} />
                    <Link
                      to={`/matches/${match.match_id}/recommend`}
                      className="btn btn--primary btn--sm"
                    >
                      AI Recommend
                    </Link>
                  </div>
                </li>
              ))}
            </ul>
          )}
        </section>

        <section className="card">
          <div className="card__header">
            <h2>My fantasy teams</h2>
            <Link to="/teams" className="btn btn--ghost btn--sm">Manage</Link>
          </div>
          {teams.length === 0 ? (
            <EmptyState message="No fantasy teams created yet. Pick a match to build one." />
          ) : (
            <ul className="list">
              {teams.slice(0, 4).map((team) => (
                <li key={team.team_id} className="list__item">
                  <div>
                    <strong>{team.team_name}</strong>
                    <div className="muted small">Team #{team.team_id}</div>
                  </div>
                  <Link to={`/teams/${team.team_id}`} className="btn btn--ghost btn--sm">
                    Open
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </section>
      </div>

      <section className="card">
        <div className="card__header">
          <h2>Fantasy leaderboard</h2>
          <Link to="/leaderboard" className="btn btn--ghost btn--sm">Open</Link>
        </div>
        <Alert type="info">
          See how the created teams rank by total fantasy points across matches.
        </Alert>
      </section>
    </div>
  )
}
