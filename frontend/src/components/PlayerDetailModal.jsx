/**
 * Player detail drawer/modal.
 *
 * Shows the real information the backend exposes for a player:
 *   - risk level + the backend's explanation (GET /api/ai/player/{id}/risk)
 *   - recent form metrics returned by the risk endpoint
 *   - the latest stored prediction if one exists, otherwise an optional
 *     "Generate prediction" button that calls POST /api/ai/predict-player.
 *
 * The parent page already loads each player's risk, so it is passed in via the
 * `risk` prop and reused here -- the risk endpoint is NOT requested again when
 * opening the modal. Only the extra data the modal adds (prediction and recent
 * performance) is fetched, and only when it is not already available.
 *
 * All numbers come from the backend; nothing is calculated or invented here.
 */
import { useEffect, useState } from 'react'
import * as api from '../api'
import { normalizeError } from '../api/client'
import { Alert, Avatar, ConfidenceMeter, Icon, Loading, RiskBadge, RiskMeter } from './ui'

export default function PlayerDetailModal({ player, matchId, risk: providedRisk, onClose }) {
  const [risk, setRisk] = useState(providedRisk ?? null)
  const [prediction, setPrediction] = useState(null)
  const [performance, setPerformance] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [predicting, setPredicting] = useState(false)

  useEffect(() => {
    let active = true
    async function load() {
      setLoading(true)
      setError('')
      try {
        // Reuse the risk the parent already loaded; only call the endpoint when
        // the parent has not provided it (e.g. it had not loaded yet).
        const [riskData, predictionData, performanceData] = await Promise.all([
          providedRisk != null
            ? Promise.resolve(providedRisk)
            : api.getPlayerRisk(player.player_id, matchId),
          api.getPrediction(player.player_id, matchId).catch(() => null),
          api.getPlayerPerformance(player.player_id).catch(() => []),
        ])
        if (!active) return
        setRisk(riskData)
        setPrediction(predictionData)
        setPerformance(Array.isArray(performanceData) ? performanceData : [])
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
  }, [player.player_id, matchId, providedRisk])

  const generatePrediction = async () => {
    setPredicting(true)
    setError('')
    try {
      const data = await api.predictPlayer(player.player_id, matchId)
      setPrediction(data)
    } catch (err) {
      setError(normalizeError(err))
    } finally {
      setPredicting(false)
    }
  }

  return (
    <div className="modal-backdrop" onClick={onClose} role="presentation">
      <div
        className="modal"
        role="dialog"
        aria-modal="true"
        aria-label={`${player.name} details`}
        onClick={(e) => e.stopPropagation()}
      >
        <div className="modal__header">
          <div className="detail-inline">
            <Avatar name={player.name} />
            <div>
              <h3 className="modal__title">{player.name}</h3>
              <p className="modal__subtitle">
                {player.role} · {player.price} Credits · {player.country}
              </p>
            </div>
          </div>
          <button type="button" className="btn btn--ghost btn--sm" onClick={onClose}>
            <Icon name="close" size={16} />
            <span>Close</span>
          </button>
        </div>

        <div className="modal__body">
          {loading && <Loading label="Loading player data..." />}
          {error && <Alert type="error">{error}</Alert>}

          {risk && (
            <section className="detail-section">
              <h4>Risk analysis</h4>
              <p className="detail-inline">
                Risk: <RiskBadge level={risk.risk_level} />
              </p>
              <RiskMeter level={risk.risk_level} />
              <p className="muted">{risk.risk_explanation}</p>
              <dl className="stats-grid">
                <div>
                  <dt>Recent average points</dt>
                  <dd>{risk.recent_average_points}</dd>
                </div>
                <div>
                  <dt>Consistency score</dt>
                  <dd>{risk.consistency_score}</dd>
                </div>
                <div>
                  <dt>Matches played</dt>
                  <dd>{risk.matches_played}</dd>
                </div>
              </dl>
              {Array.isArray(risk.recent_points) && risk.recent_points.length > 0 && (
                <p className="muted small">
                  Recent points: {risk.recent_points.join(', ')}
                </p>
              )}
            </section>
          )}

          <section className="detail-section">
            <h4>Prediction</h4>
            {prediction ? (
              <>
                <dl className="stats-grid">
                  <div>
                    <dt>Predicted points</dt>
                    <dd>{prediction.predicted_points}</dd>
                  </div>
                  <div>
                    <dt>Confidence</dt>
                    <dd>{prediction.confidence}</dd>
                  </div>
                  <div>
                    <dt>Model</dt>
                    <dd>{prediction.model_version}</dd>
                  </div>
                </dl>
                <ConfidenceMeter value={prediction.confidence} />
                <p className="muted small">
                  Confidence is a model-quality / data-sufficiency indicator
                  (higher = more trustworthy), not a probability. Predictions use
                  historical/sample data and are not guaranteed match outcomes.
                </p>
              </>
            ) : (
              <>
                <p className="muted">No stored prediction yet for this match.</p>
                <button
                  type="button"
                  className="btn"
                  onClick={generatePrediction}
                  disabled={predicting}
                >
                  {predicting ? 'Generating...' : 'Generate prediction'}
                </button>
              </>
            )}
          </section>

          <section className="detail-section">
            <h4>Recent form</h4>
            {performance.length === 0 ? (
              <p className="muted">No historical performance recorded.</p>
            ) : (
              <div className="table-wrap">
                <table className="table">
                  <thead>
                    <tr>
                      <th>Match</th>
                      <th className="num">Runs</th>
                      <th className="num">Wkts</th>
                      <th className="num">Catches</th>
                      <th className="num">Sixes</th>
                      <th className="num">Pts</th>
                    </tr>
                  </thead>
                  <tbody>
                    {performance.map((row) => (
                      <tr key={row.id}>
                        <td>#{row.match_id}</td>
                        <td className="num">{row.runs}</td>
                        <td className="num">{row.wickets}</td>
                        <td className="num">{row.catches}</td>
                        <td className="num">{row.sixes}</td>
                        <td className="num">{row.fantasy_points}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </section>
        </div>
      </div>
    </div>
  )
}
