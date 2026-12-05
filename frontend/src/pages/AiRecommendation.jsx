/**
 * AI team recommendation (protected).
 *
 * Calls the Phase 6 endpoint `POST /api/ai/recommend-team` and renders the
 * backend's recommended XI together with the totals, captain/vice-captain and
 * explanation. React does NOT re-implement any of the recommendation logic --
 * it only displays what the backend returns.
 *
 * Visually this page is the highlight of the app: it uses the violet "AI"
 * accent exclusively, so AI-related surfaces are instantly recognisable.
 */
import { useCallback, useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'

import * as api from '../api'
import { normalizeError } from '../api/client'
import {
  AIBadge,
  Alert,
  Avatar,
  EmptyState,
  ErrorState,
  Icon,
  Loading,
  RiskBadge,
  RoleTag,
  StatCard,
} from '../components/ui'
import { formatCurrency, formatNumber } from '../utils/format'

export default function AiRecommendation() {
  const { matchId } = useParams()

  const [match, setMatch] = useState(null)
  const [recommendation, setRecommendation] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const run = useCallback(async () => {
    setLoading(true)
    setError('')
    setRecommendation(null)
    try {
      const [matchData, rec] = await Promise.all([
        api.getMatch(matchId),
        api.recommendTeam(Number(matchId)),
      ])
      setMatch(matchData)
      setRecommendation(rec)
    } catch (err) {
      setError(normalizeError(err))
    } finally {
      setLoading(false)
    }
  }, [matchId])

  useEffect(() => {
    run()
  }, [run])

  const nameById = (id) =>
    recommendation?.players?.find((p) => p.player_id === id)?.name || `#${id}`

  return (
    <div className="page">
      <Link to={`/matches/${matchId}`} className="back-link">← Back to match</Link>

      <section className="ai-banner">
        <div>
          <AIBadge>AI Recommendation</AIBadge>
          <h1 className="ai-banner__title">Optimal XI</h1>
          <p className="ai-banner__subtitle">
            {match ? `${match.team_a} vs ${match.team_b}` : `Match #${matchId}`} — built from
            historical/sample data and predicted points.
          </p>
        </div>
        <button type="button" className="btn btn--ai" onClick={run} disabled={loading}>
          <Icon name="sparkles" size={16} />
          {loading ? 'Running...' : 'Regenerate'}
        </button>
      </section>

      {loading && <Loading label="Generating the optimal team..." />}
      {error && !loading && <ErrorState message={error} onRetry={run} />}

      {!loading && !error && !recommendation && (
        <EmptyState message="No recommendation available for this match." />
      )}

      {!loading && !error && recommendation && (
        <>
          <div className="stat-row">
            <StatCard
              icon="wallet"
              tone="ai"
              value={formatCurrency(recommendation.total_cost)}
              label="Total cost"
            />
            <StatCard
              icon="wallet"
              tone="ai"
              value={formatCurrency(recommendation.remaining_budget)}
              label="Remaining budget"
            />
            <StatCard
              icon="target"
              tone="ai"
              value={formatNumber(recommendation.predicted_total_points)}
              label="Predicted points"
            />
            <StatCard
              icon="shield"
              tone="ai"
              value={<RiskBadge level={recommendation.overall_risk} />}
              label="Overall risk"
            />
          </div>

          <div className="grid grid--2">
            <section className="card card--ai">
              <div className="card__header">
                <h2>Captain</h2>
                <span className="tag tag--captain">C</span>
              </div>
              <p className="lead">{nameById(recommendation.captain_id)}</p>
              <p className="muted small">{recommendation.captain_reason}</p>
            </section>
            <section className="card card--ai">
              <div className="card__header">
                <h2>Vice-captain</h2>
                <span className="tag tag--vc">VC</span>
              </div>
              <p className="lead">{nameById(recommendation.vice_captain_id)}</p>
              <p className="muted small">{recommendation.vice_captain_reason}</p>
            </section>
          </div>

          <section className="card card--ai">
            <div className="card__header">
              <h2>Recommended XI ({recommendation.players.length})</h2>
              <div className="role-summary">
                {Object.entries(recommendation.role_summary || {}).map(([role, count]) => (
                  <span key={role} className="tag">{role}: {count}</span>
                ))}
              </div>
            </div>
            <div className="table-wrap">
              <table className="table">
                <thead>
                  <tr>
                    <th>Player</th>
                    <th>Role</th>
                    <th className="num">Price</th>
                    <th className="num">Pred. pts</th>
                    <th className="num">Score</th>
                    <th>Risk</th>
                    <th>Reason</th>
                  </tr>
                </thead>
                <tbody>
                  {recommendation.players.map((player) => {
                    const isCaptain = player.player_id === recommendation.captain_id
                    const isVice = player.player_id === recommendation.vice_captain_id
                    return (
                      <tr key={player.player_id} className={isCaptain ? 'row--captain' : ''}>
                        <td>
                          <div className="table__cell-main">
                            <Avatar name={player.name} size="sm" />
                            <span>
                              <strong>{player.name}</strong>
                              {isCaptain && <span className="tag tag--captain">C</span>}
                              {isVice && <span className="tag tag--vc">VC</span>}
                            </span>
                          </div>
                        </td>
                        <td><RoleTag role={player.role} /></td>
                        <td className="num">{formatCurrency(player.price)}</td>
                        <td className="num">{formatNumber(player.predicted_points)}</td>
                        <td className="num">{formatNumber(player.recommendation_score)}</td>
                        <td><RiskBadge level={player.risk_level} /></td>
                        <td className="muted small">{player.reason}</td>
                      </tr>
                    )
                  })}
                </tbody>
              </table>
            </div>
          </section>

          <section className="card card--ai">
            <div className="card__header">
              <h2>Team explanation</h2>
              <AIBadge>Model insight</AIBadge>
            </div>
            <Alert type="info">{recommendation.explanation}</Alert>
            <p className="muted small">
              Recommendations are generated from historical/sample data and predicted
              points; they are decision support, not guaranteed results.
            </p>
          </section>
        </>
      )}
    </div>
  )
}
