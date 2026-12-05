/**
 * My fantasy teams (protected) -- the "Fantasy Team View" list.
 *
 * Lists only the authenticated user's teams (the backend enforces ownership).
 * Each entry links to the full team detail view.
 */
import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'

import * as api from '../api'
import { normalizeError } from '../api/client'
import { EmptyState, ErrorState, Loading } from '../components/ui'
import { formatDateTime } from '../utils/format'

export default function MyTeams() {
  const [teams, setTeams] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const load = async () => {
    setLoading(true)
    setError('')
    try {
      const data = await api.listMyTeams()
      setTeams(data)
    } catch (err) {
      setError(normalizeError(err))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    load()
  }, [])

  if (loading) return <Loading label="Loading your teams..." />
  if (error) return <ErrorState message={error} onRetry={load} />

  return (
    <div className="page">
      <header className="page__header">
        <div>
          <h1>My Teams</h1>
          <p className="muted">
            {teams.length > 0
              ? `${teams.length} team${teams.length === 1 ? '' : 's'} created.`
              : 'Teams you have created.'}
          </p>
        </div>
        <Link to="/matches" className="btn btn--primary btn--sm">Build a new team</Link>
      </header>

      {teams.length === 0 ? (
        <EmptyState
          message="No fantasy teams created yet."
          action={<Link to="/matches" className="btn btn--primary">Browse matches</Link>}
        />
      ) : (
        <div className="table-wrap card">
          <table className="table">
            <thead>
              <tr>
                <th>Team</th>
                <th>Match</th>
                <th>Created</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              {teams.map((team) => (
                <tr key={team.team_id}>
                  <td>
                    <strong>{team.team_name}</strong>
                    <div className="muted small">Team #{team.team_id}</div>
                  </td>
                  <td>Match #{team.match_id}</td>
                  <td className="muted small">{formatDateTime(team.created_at)}</td>
                  <td className="num">
                    <Link to={`/teams/${team.team_id}`} className="btn btn--ghost btn--sm">
                      View
                    </Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}
