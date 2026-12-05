/**
 * Manual team builder (protected).
 *
 * Uses the existing authenticated team endpoints:
 *   POST   /api/teams                        -> create the team
 *   POST   /api/teams/{id}/players           -> add a player
 *   DELETE /api/teams/{id}/players/{player_id} -> remove a player
 *   PUT    /api/teams/{id}/captain           -> set captain
 *   PUT    /api/teams/{id}/vice-captain      -> set vice-captain
 *   GET    /api/teams/{id}                   -> team detail
 *   GET    /api/teams/{id}/validate          -> authoritative validation
 *
 * Budget/team-size/role limits are read from `/api/config` (the backend's own
 * values) and shown to the user. The backend stays the final authority: this
 * page simply surfaces the errors it returns.
 */
import { useCallback, useEffect, useMemo, useState } from 'react'
import { Link, useParams } from 'react-router-dom'

import * as api from '../api'
import { normalizeError } from '../api/client'
import { Alert, Avatar, EmptyState, ErrorState, Loading, RoleTag, StatCard } from '../components/ui'
import { formatCredits, formatNumber } from '../utils/format'

const ROLES = ['', 'Batsman', 'Bowler', 'All-Rounder', 'Wicket-Keeper']

export default function TeamBuilder() {
  const { matchId } = useParams()

  const [config, setConfig] = useState(null)
  const [match, setMatch] = useState(null)
  const [players, setPlayers] = useState([])

  const [teamId, setTeamId] = useState(null)
  const [team, setTeam] = useState(null)

  const [loading, setLoading] = useState(true)
  const [teamLoading, setTeamLoading] = useState(false)
  const [error, setError] = useState('')
  const [actionError, setActionError] = useState('')
  const [success, setSuccess] = useState('')

  const [teamName, setTeamName] = useState('')
  const [creating, setCreating] = useState(false)

  const [roleFilter, setRoleFilter] = useState('')
  const [search, setSearch] = useState('')
  const [busyPlayerId, setBusyPlayerId] = useState(null)
  const [validating, setValidating] = useState(false)
  const [validation, setValidation] = useState(null)

  // --- initial load ---------------------------------------------------------
  useEffect(() => {
    let active = true
    async function load() {
      setLoading(true)
      setError('')
      try {
        const [configData, matchData, playerData, teamsData] = await Promise.all([
          api.getConfig(),
          api.getMatch(matchId),
          api.listPlayers(),
          api.listMyTeams(),
        ])
        if (!active) return
        setConfig(configData)
        setMatch(matchData)
        setPlayers(playerData)

        // Reuse an existing team for this match if the user already has one.
        const existing = teamsData.find((t) => t.match_id === Number(matchId))
        if (existing) setTeamId(existing.team_id)
      } catch (err) {
        if (active) setError(normalizeError(err))
      } finally {
        if (active) setLoading(false)
      }
    }
    load()
    return () => {
      active = false
    }
  }, [matchId])

  // --- team detail refresh --------------------------------------------------
  const loadTeam = useCallback(async () => {
    setTeamLoading(true)
    setActionError('')
    try {
      const detail = await api.getTeam(teamId)
      setTeam(detail)
      setValidation(null)
    } catch (err) {
      setActionError(normalizeError(err))
    } finally {
      setTeamLoading(false)
    }
  }, [teamId])

  useEffect(() => {
    if (teamId) loadTeam()
  }, [teamId, loadTeam])

  const selected = team?.players || []
  const selectedIds = useMemo(
    () => new Set(selected.map((p) => p.player_id)),
    [selected],
  )

  const budget = config?.fantasy_budget ?? 0
  const teamSize = config?.team_size ?? 11
  const budgetUsed = selected.reduce((sum, p) => sum + Number(p.price || 0), 0)
  const remaining = budget - budgetUsed

  const roleCounts = useMemo(() => {
    const counts = {}
    selected.forEach((p) => {
      counts[p.role] = (counts[p.role] || 0) + 1
    })
    return counts
  }, [selected])

  const available = useMemo(() => {
    const term = search.trim().toLowerCase()
    return players.filter((p) => {
      if (roleFilter && p.role !== roleFilter) return false
      if (term && !p.name.toLowerCase().includes(term)) return false
      return true
    })
  }, [players, roleFilter, search])

  // --- actions --------------------------------------------------------------
  const handleCreate = async (event) => {
    event.preventDefault()
    setCreating(true)
    setActionError('')
    setSuccess('')
    try {
      const created = await api.createTeam({
        team_name: teamName.trim(),
        match_id: Number(matchId),
      })
      setTeamId(created.team_id)
      setSuccess('Team created. Now add your players.')
    } catch (err) {
      setActionError(normalizeError(err))
    } finally {
      setCreating(false)
    }
  }

  const runPlayerAction = async (playerId, action, successMessage) => {
    setBusyPlayerId(playerId)
    setActionError('')
    setSuccess('')
    try {
      await action()
      if (successMessage) setSuccess(successMessage)
      await loadTeam()
    } catch (err) {
      setActionError(normalizeError(err))
    } finally {
      setBusyPlayerId(null)
    }
  }

  const addPlayer = (playerId) =>
    runPlayerAction(
      playerId,
      () => api.addTeamPlayer(teamId, playerId),
      'Player added.',
    )

  const removePlayer = (playerId) =>
    runPlayerAction(
      playerId,
      () => api.removeTeamPlayer(teamId, playerId),
      'Player removed.',
    )

  const makeCaptain = (playerId) =>
    runPlayerAction(
      playerId,
      () => api.setCaptain(teamId, playerId),
      'Captain updated.',
    )

  const makeViceCaptain = (playerId) =>
    runPlayerAction(
      playerId,
      () => api.setViceCaptain(teamId, playerId),
      'Vice-captain updated.',
    )

  const handleValidate = async () => {
    setValidating(true)
    setActionError('')
    try {
      const result = await api.validateTeam(teamId)
      setValidation(result)
    } catch (err) {
      setActionError(normalizeError(err))
    } finally {
      setValidating(false)
    }
  }

  // --- render ---------------------------------------------------------------
  if (loading) return <Loading label="Loading team builder..." />
  if (error) return <ErrorState message={error} onRetry={() => window.location.reload()} />

  return (
    <div className="page">
      <Link to={`/matches/${matchId}`} className="back-link">← Back to match</Link>

      <header className="page__header">
        <div>
          <h1>Build your team</h1>
          <p className="muted">
            {match ? `${match.team_a} vs ${match.team_b}` : `Match #${matchId}`}
          </p>
        </div>
      </header>

      <Alert type="error">{actionError}</Alert>
      <Alert type="success">{success}</Alert>

      {!teamId ? (
        <section className="card card--narrow">
          <h2>Create a team</h2>
          <p className="muted">
            Give your team a name to start picking players for this match.
          </p>
          <form className="form" onSubmit={handleCreate}>
            <label className="field">
              <span>Team name</span>
              <input
                type="text"
                className="input"
                value={teamName}
                onChange={(e) => setTeamName(e.target.value)}
                placeholder="e.g. Jaipur Kings"
                maxLength={100}
                required
              />
            </label>
            <button type="submit" className="btn btn--primary" disabled={creating}>
              {creating ? 'Creating...' : 'Create team'}
            </button>
          </form>
        </section>
      ) : (
        <>
          <div className="stat-row">
            <StatCard
              icon="users"
              value={`${selected.length} / ${teamSize}`}
              label="Selected players"
            />
            <StatCard
              icon="wallet"
              value={`${formatNumber(budgetUsed)} / ${formatCredits(budget)}`}
              label="Budget used"
            />
            <StatCard
              icon="wallet"
              value={formatCredits(remaining)}
              label="Remaining"
              valueClassName={remaining < 0 ? 'stat-card__value--danger' : ''}
            />
            <StatCard icon="target" value={team?.captain || '—'} label="Captain" />
            <StatCard icon="target" value={team?.vice_captain || '—'} label="Vice-captain" />
          </div>

          <div className="progress" role="presentation" title="Budget used">
            <div
              className={`progress__fill${budgetUsed > budget ? ' progress__fill--over' : ''}`}
              style={{
                width: `${budget > 0 ? Math.min(100, (budgetUsed / budget) * 100) : 0}%`,
              }}
            />
          </div>

          {config && (
            <section className="card">
              <h2>Role rules</h2>
              <div className="role-summary">
                {Object.entries(config.role_limits).map(([role, limits]) => (
                  <span key={role} className="tag">
                    {role}: {roleCounts[role] || 0} (min {limits.min}, max {limits.max})
                  </span>
                ))}
              </div>
            </section>
          )}

          <div className="grid grid--2">
            <section className="card">
              <div className="card__header">
                <h2>Selected ({selected.length})</h2>
                <button
                  type="button"
                  className="btn btn--ghost btn--sm"
                  onClick={handleValidate}
                  disabled={validating}
                >
                  {validating ? 'Checking...' : 'Validate team'}
                </button>
              </div>

              {validation && (
                <Alert type={validation.valid ? 'success' : 'error'}>
                  {validation.valid ? (
                    <span>Team is valid. ✅</span>
                  ) : (
                    <ul className="alert__list">
                      {validation.errors.map((msg) => (
                        <li key={msg}>{msg}</li>
                      ))}
                    </ul>
                  )}
                </Alert>
              )}

              {teamLoading && <Loading label="Updating team..." />}

              {selected.length === 0 ? (
                <EmptyState message="No players selected yet." />
              ) : (
                <ul className="player-list">
                  {selected.map((player) => (
                    <li key={player.player_id} className="player-row">
                      <div className="player-row__info">
                        <Avatar name={player.name} size="sm" />
                        <div className="player-row__text">
                          <span>
                            <strong>{player.name}</strong>
                            {player.is_captain && <span className="tag tag--captain">C</span>}
                            {player.is_vice_captain && <span className="tag tag--vc">VC</span>}
                          </span>
                          <div className="muted small">
                            <RoleTag role={player.role} /> {formatCredits(player.price)}
                          </div>
                        </div>
                      </div>
                      <div className="player-row__actions">
                        <button
                          type="button"
                          className="btn btn--ghost btn--sm"
                          onClick={() => makeCaptain(player.player_id)}
                          disabled={busyPlayerId === player.player_id}
                        >
                          Captain
                        </button>
                        <button
                          type="button"
                          className="btn btn--ghost btn--sm"
                          onClick={() => makeViceCaptain(player.player_id)}
                          disabled={busyPlayerId === player.player_id}
                        >
                          VC
                        </button>
                        <button
                          type="button"
                          className="btn btn--danger btn--sm"
                          onClick={() => removePlayer(player.player_id)}
                          disabled={busyPlayerId === player.player_id}
                        >
                          Remove
                        </button>
                      </div>
                    </li>
                  ))}
                </ul>
              )}
            </section>

            <section className="card">
              <div className="card__header">
                <h2>Available players</h2>
                <div className="filters">
                  <input
                    type="search"
                    className="input input--sm"
                    placeholder="Search..."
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

              {available.length === 0 ? (
                <EmptyState message="No players match your filters." />
              ) : (
                <ul className="player-list player-list--scroll">
                  {available.map((player) => {
                    const isSelected = selectedIds.has(player.player_id)
                    const full = selected.length >= teamSize
                    return (
                      <li key={player.player_id} className="player-row">
                        <div className="player-row__info">
                          <Avatar name={player.name} size="sm" />
                          <div className="player-row__text">
                            <strong>{player.name}</strong>
                            <div className="muted small">
                              <RoleTag role={player.role} /> {formatCredits(player.price)}
                            </div>
                          </div>
                        </div>
                        <button
                          type="button"
                          className="btn btn--primary btn--sm"
                          onClick={() => addPlayer(player.player_id)}
                          disabled={isSelected || full || busyPlayerId === player.player_id}
                        >
                          {isSelected ? 'Added' : 'Add'}
                        </button>
                      </li>
                    )
                  })}
                </ul>
              )}
            </section>
          </div>
        </>
      )}
    </div>
  )
}
