/**
 * Fantasy team detail (protected).
 *
 * Shows a saved team's players, captain, vice-captain, the backend's
 * validation result, and (when the team has scored) its total points from the
 * leaderboard. Ownership is enforced by the backend.
 */
import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'

import * as api from '../api'
import { normalizeError } from '../api/client'
import { Alert, ErrorState, Loading, RoleTag } from '../components/ui'
import { formatCurrency, formatDateTime, formatNumber } from '../utils/format'

export default function TeamDetail() {
  const { teamId } = useParams()

  const [team, setTeam] = useState(null)
  const [points, setPoints] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [validating, setValidating] = useState(false)
  const [validation, setValidation] = useState(null)

  const load = async () => {
    setLoading(true)
    setError('')
    try {
      const detail = await api.getTeam(teamId)
      setTeam(detail)
      setValidation(detail.validation)

      // Points live on the leaderboard; best-effort lookup for this team.
      try {
        const board = await api.getLeaderboard(detail.match_id)
        const row = board.find((entry) => entry.team_id === Number(teamId))
        setPoints(row ? row.total_points : null)
      } catch {
        setPoints(null)
      }
    } catch (err) {
      setError(normalizeError(err))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    load()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [teamId])

  const handleValidate = async () => {
    setValidating(true)
    try {
      const result = await api.validateTeam(teamId)
      setValidation(result)
    } catch (err) {
      setError(normalizeError(err))
    } finally {
      setValidating(false)
    }
  }

  if (loading) return <Loading label="Loading team..." />
  if (error && !team) return <ErrorState message={error} onRetry={load} />
  if (!team) return null

  return (
    <div className="page">
      <Link to="/teams" className="back-link">← Back to my teams</Link>

      <header className="page__header">
        <div>
          <h1>{team.team_name}</h1>
          <p className="muted">
            {team.match ? `${team.match.team_a} vs ${team.match.team_b}` : `Match #${team.match_id}`}
            {' · '}Created {formatDateTime(team.created_at)}
          </p>
        </div>
        <div className="page__header-actions">
          <Link to={`/matches/${team.match_id}/build`} className="btn btn--primary btn--sm">
            Edit in builder
          </Link>
          <button
            type="button"
            className="btn btn--ghost btn--sm"
            onClick={handleValidate}
            disabled={validating}
          >
            {validating ? 'Checking...' : 'Validate'}
          </button>
        </div>
      </header>

      <div className="stat-row">
        <div className="stat-card">
          <span className="stat-card__value">{team.players.length}</span>
          <span className="stat-card__label">Players</span>
        </div>
        <div className="stat-card">
          <span className="stat-card__value">
            {formatCurrency(team.validation?.budget_used ?? 0)}
          </span>
          <span className="stat-card__label">Budget used</span>
        </div>
        <div className="stat-card">
          <span className="stat-card__value">{team.captain || '—'}</span>
          <span className="stat-card__label">Captain</span>
        </div>
        <div className="stat-card">
          <span className="stat-card__value">{team.vice_captain || '—'}</span>
          <span className="stat-card__label">Vice-captain</span>
        </div>
        <div className="stat-card">
          <span className="stat-card__value">{points != null ? formatNumber(points) : '—'}</span>
          <span className="stat-card__label">Total points</span>
        </div>
      </div>

      {validation && (
        <Alert type={validation.valid ? 'success' : 'error'}>
          {validation.valid ? (
            <span>Team is valid.</span>
          ) : (
            <ul className="alert__list">
              {validation.errors.map((msg) => (
                <li key={msg}>{msg}</li>
              ))}
            </ul>
          )}
        </Alert>
      )}

      <section className="card">
        <h2>Players</h2>
        <div className="table-wrap">
          <table className="table">
            <thead>
              <tr>
                <th>Player</th>
                <th>Role</th>
                <th className="num">Price</th>
                <th>Role in team</th>
              </tr>
            </thead>
            <tbody>
              {team.players.map((player) => (
                <tr key={player.player_id}>
                  <td><strong>{player.name}</strong></td>
                  <td><RoleTag role={player.role} /></td>
                  <td className="num">{formatCurrency(player.price)}</td>
                  <td>
                    {player.is_captain && <span className="tag tag--captain">Captain</span>}
                    {player.is_vice_captain && <span className="tag tag--vc">Vice-captain</span>}
                    {!player.is_captain && !player.is_vice_captain && (
                      <span className="muted small">—</span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  )
}
