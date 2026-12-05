/**
 * Leaderboard (protected).
 *
 * Uses `GET /api/points/leaderboard` (optionally filtered by match). Shows the
 * rank, user, team and total points exactly as returned by the backend.
 */
import { useEffect, useState } from 'react'

import * as api from '../api'
import { normalizeError } from '../api/client'
import { Avatar, EmptyState, ErrorState, Loading, RankMedal } from '../components/ui'
import { formatNumber } from '../utils/format'

export default function Leaderboard() {
  const [entries, setEntries] = useState([])
  const [matches, setMatches] = useState([])
  const [matchId, setMatchId] = useState('')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    api
      .listMatches()
      .then(setMatches)
      .catch(() => setMatches([]))
  }, [])

  const load = async (nextMatchId = matchId) => {
    setLoading(true)
    setError('')
    try {
      const data = await api.getLeaderboard(nextMatchId || undefined)
      setEntries(data)
    } catch (err) {
      setError(normalizeError(err))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    load(matchId)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [matchId])

  return (
    <div className="page">
      <header className="page__header">
        <div>
          <h1>Leaderboard</h1>
          <p className="muted">Ranked by total fantasy points.</p>
        </div>
        <select
          className="input input--sm"
          value={matchId}
          onChange={(e) => setMatchId(e.target.value)}
        >
          <option value="">All matches</option>
          {matches.map((match) => (
            <option key={match.match_id} value={match.match_id}>
              {match.team_a} vs {match.team_b}
            </option>
          ))}
        </select>
      </header>

      {loading && <Loading label="Loading leaderboard..." />}
      {error && !loading && <ErrorState message={error} onRetry={() => load(matchId)} />}

      {!loading && !error && entries.length === 0 && (
        <EmptyState message="No points recorded yet. Results appear once matches are scored." />
      )}

      {!loading && !error && entries.length > 0 && (
        <div className="table-wrap card">
          <table className="table">
            <thead>
              <tr>
                <th className="num">Rank</th>
                <th>User</th>
                <th>Team</th>
                <th className="num">Points</th>
              </tr>
            </thead>
            <tbody>
              {entries.map((entry) => (
                <tr key={`${entry.team_id}-${entry.match_id}`}>
                  <td className="num"><RankMedal rank={entry.rank} /></td>
                  <td>
                    <div className="table__cell-main">
                      <Avatar name={entry.user_name} size="sm" />
                      {entry.user_name}
                    </div>
                  </td>
                  <td>{entry.team_name}</td>
                  <td className="num">{formatNumber(entry.total_points)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}
