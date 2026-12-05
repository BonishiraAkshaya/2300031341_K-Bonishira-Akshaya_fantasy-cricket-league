/**
 * Match details / player selection (protected).
 *
 * Shows the match info and the full player pool. The match and player list are
 * loaded first and rendered immediately; each player's risk assessment is then
 * streamed in progressively (small batches) so a slow risk call never blocks
 * the table. Risk results are cached in the API layer, so reopening a player or
 * revisiting the page does not request the same data again. Clicking a player
 * opens the detail modal for the full prediction/performance view.
 *
 * All numbers come from the backend; React calculates nothing here.
 */
import { useEffect, useMemo, useState } from 'react'
import { Link, useParams } from 'react-router-dom'

import * as api from '../api'
import { normalizeError } from '../api/client'
import PlayerDetailModal from '../components/PlayerDetailModal'
import { EmptyState, ErrorState, Loading, RiskBadge, RoleTag, StatusBadge } from '../components/ui'
import { formatCurrency, formatDateTime, formatNumber } from '../utils/format'

const ROLES = ['', 'Batsman', 'Bowler', 'All-Rounder', 'Wicket-Keeper']

// How many risk requests are fired at once while loading progressively. Kept
// small so the (single-instance) backend is never flooded with one request per
// player all at the same time.
const RISK_BATCH_SIZE = 5

export default function MatchDetail() {
  const { matchId } = useParams()

  const [match, setMatch] = useState(null)
  const [players, setPlayers] = useState([])
  const [risks, setRisks] = useState({})
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [roleFilter, setRoleFilter] = useState('')
  const [search, setSearch] = useState('')
  const [selected, setSelected] = useState(null)

  // Load only the match + player list. The page renders as soon as these are
  // available; risk data arrives separately (see the effect below).
  const load = async () => {
    setLoading(true)
    setError('')
    setRisks({})
    try {
      const [matchData, playerData] = await Promise.all([
        api.getMatch(matchId),
        api.listPlayers(),
      ])
      setMatch(matchData)
      setPlayers(playerData)
    } catch (err) {
      setError(normalizeError(err))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    load()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [matchId])

  // Progressively fetch each player's risk in small batches, merging results
  // into state as each batch resolves. Failures are tolerated so one bad player
  // never breaks the whole page.
  useEffect(() => {
    if (players.length === 0) return undefined
    let active = true

    async function run() {
      for (let i = 0; i < players.length; i += RISK_BATCH_SIZE) {
        if (!active) return
        const batch = players.slice(i, i + RISK_BATCH_SIZE)
        const results = await Promise.allSettled(
          batch.map((p) => api.getPlayerRisk(p.player_id, matchId)),
        )
        if (!active) return
        setRisks((prev) => {
          const next = { ...prev }
          results.forEach((result, index) => {
            if (result.status === 'fulfilled') {
              next[batch[index].player_id] = result.value
            }
          })
          return next
        })
      }
    }

    run()
    return () => {
      active = false
    }
  }, [players, matchId])

  const filtered = useMemo(() => {
    const term = search.trim().toLowerCase()
    return players.filter((p) => {
      if (roleFilter && p.role !== roleFilter) return false
      if (term && !p.name.toLowerCase().includes(term)) return false
      return true
    })
  }, [players, roleFilter, search])

  if (loading) return <Loading label="Loading match and players..." />
  if (error) return <ErrorState message={error} onRetry={load} />
  if (!match) return null

  const isUpcoming = match.status === 'UPCOMING'

  return (
    <div className="page">
      <Link to="/matches" className="back-link">← Back to matches</Link>

      <header className="page__header">
        <div>
          <h1>
            {match.team_a} <span className="muted">vs</span> {match.team_b}
          </h1>
          <p className="muted">
            {formatDateTime(match.match_date)}
            {match.venue ? ` · ${match.venue}` : ''}
          </p>
        </div>
        <div className="page__header-actions">
          <StatusBadge status={match.status} />
          {isUpcoming && (
            <>
              <Link to={`/matches/${matchId}/build`} className="btn btn--primary btn--sm">
                Build Team
              </Link>
              <Link to={`/matches/${matchId}/recommend`} className="btn btn--accent btn--sm">
                AI Recommend
              </Link>
            </>
          )}
        </div>
      </header>

      <section className="card">
        <div className="card__header">
          <h2>Players ({filtered.length})</h2>
          <div className="filters">
            <input
              type="search"
              className="input input--sm"
              placeholder="Search players..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
            <select
              className="input input--sm"
              value={roleFilter}
              onChange={(e) => setRoleFilter(e.target.value)}
            >
              {ROLES.map((role) => (
                <option key={role || 'all'} value={role}>
                  {role || 'All roles'}
                </option>
              ))}
            </select>
          </div>
        </div>

        {filtered.length === 0 ? (
          <EmptyState message="No players match your filters." />
        ) : (
          <div className="table-wrap">
            <table className="table">
              <thead>
                <tr>
                  <th>Player</th>
                  <th>Role</th>
                  <th className="num">Price</th>
                  <th>Risk</th>
                  <th className="num">Predicted</th>
                  <th></th>
                </tr>
              </thead>
              <tbody>
                {filtered.map((player) => {
                  const risk = risks[player.player_id]
                  return (
                    <tr key={player.player_id}>
                      <td>
                        <strong>{player.name}</strong>
                        <div className="muted small">{player.country}</div>
                      </td>
                      <td><RoleTag role={player.role} /></td>
                      <td className="num">{formatCurrency(player.price)}</td>
                      <td><RiskBadge level={risk?.risk_level} /></td>
                      <td className="num">
                        {risk?.predicted_points != null
                          ? formatNumber(risk.predicted_points)
                          : '—'}
                      </td>
                      <td className="num">
                        <button
                          type="button"
                          className="btn btn--ghost btn--sm"
                          onClick={() => setSelected(player)}
                        >
                          Details
                        </button>
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {selected && (
        <PlayerDetailModal
          player={selected}
          matchId={matchId}
          risk={risks[selected.player_id]}
          onClose={() => setSelected(null)}
        />
      )}
    </div>
  )
}
