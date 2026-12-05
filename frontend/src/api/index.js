/**
 * Typed-ish wrappers around every backend endpoint the UI uses.
 *
 * Keeping all URLs here (instead of inside components) means the API surface is
 * defined once and easy to audit. Every function returns the response `data`.
 *
 * Safe read-only (GET) endpoints are routed through a tiny in-memory cache with
 * in-flight deduplication (see ./cache). Mutations (POST/PUT/DELETE) are never
 * cached; after a successful mutation the affected read caches are invalidated
 * so the next navigation shows fresh data.
 */
import client from './client'
import { buildCacheKey, cachedGet, invalidateAll, invalidate } from './cache'

// --- Auth -------------------------------------------------------------------
export const register = (payload) =>
  client.post('/api/auth/register', payload).then((r) => r.data)

export const login = (email, password) =>
  client.post('/api/auth/login', { email, password }).then((r) => r.data)

// Current user is intentionally NOT cached: it must always reflect the live
// session, and it is only requested once per app load by AuthContext.
export const getMe = () => client.get('/api/auth/me').then((r) => r.data)

/** Clear every cached read (used on logout so the next user starts clean). */
export const clearApiCache = () => invalidateAll()

// --- Config (fantasy rules from the backend) --------------------------------
export const getConfig = () =>
  cachedGet(buildCacheKey('/api/config'), () =>
    client.get('/api/config').then((r) => r.data),
  )

// --- Matches ----------------------------------------------------------------
export const listMatches = (status) => {
  const params = status ? { status } : undefined
  return cachedGet(buildCacheKey('/api/matches', params), () =>
    client.get('/api/matches', { params: params || {} }).then((r) => r.data),
  )
}

export const getMatch = (matchId) =>
  cachedGet(buildCacheKey(`/api/matches/${matchId}`), () =>
    client.get(`/api/matches/${matchId}`).then((r) => r.data),
  )

// --- Players ----------------------------------------------------------------
export const listPlayers = (params = {}) =>
  cachedGet(buildCacheKey('/api/players', params), () =>
    client.get('/api/players', { params }).then((r) => r.data),
  )

export const getPlayer = (playerId) =>
  cachedGet(buildCacheKey(`/api/players/${playerId}`), () =>
    client.get(`/api/players/${playerId}`).then((r) => r.data),
  )

export const getPlayerPerformance = (playerId) =>
  cachedGet(buildCacheKey(`/api/players/${playerId}/performance`), () =>
    client.get(`/api/players/${playerId}/performance`).then((r) => r.data),
  )

// --- Teams ------------------------------------------------------------------
export const listMyTeams = () =>
  cachedGet(buildCacheKey('/api/teams'), () =>
    client.get('/api/teams').then((r) => r.data),
  )

export const getTeam = (teamId) =>
  cachedGet(buildCacheKey(`/api/teams/${teamId}`), () =>
    client.get(`/api/teams/${teamId}`).then((r) => r.data),
  )

export const validateTeam = (teamId) =>
  cachedGet(buildCacheKey(`/api/teams/${teamId}/validate`), () =>
    client.get(`/api/teams/${teamId}/validate`).then((r) => r.data),
  )

// Team mutations never get cached; each drops the whole `/api/teams` read cache
// (list + detail + validation) so dashboards/lists refresh on next read.
const afterTeamMutation = (data) => {
  invalidate('/api/teams')
  return data
}

export const createTeam = (payload) =>
  client.post('/api/teams', payload).then((r) => afterTeamMutation(r.data))

export const addTeamPlayer = (teamId, playerId) =>
  client
    .post(`/api/teams/${teamId}/players`, { player_id: playerId })
    .then((r) => afterTeamMutation(r.data))

export const removeTeamPlayer = (teamId, playerId) =>
  client
    .delete(`/api/teams/${teamId}/players/${playerId}`)
    .then((r) => afterTeamMutation(r.data))

export const setCaptain = (teamId, playerId) =>
  client
    .put(`/api/teams/${teamId}/captain`, { player_id: playerId })
    .then((r) => afterTeamMutation(r.data))

export const setViceCaptain = (teamId, playerId) =>
  client
    .put(`/api/teams/${teamId}/vice-captain`, { player_id: playerId })
    .then((r) => afterTeamMutation(r.data))

// --- AI ---------------------------------------------------------------------
export const predictPlayer = (playerId, matchId) =>
  client
    .post('/api/ai/predict-player', { player_id: playerId, match_id: matchId })
    .then((r) => {
      // A new prediction changes this player's risk/prediction reads.
      invalidate(`/api/ai/player/${playerId}`)
      return r.data
    })

export const getPrediction = (playerId, matchId) =>
  cachedGet(buildCacheKey(`/api/ai/player/${playerId}/prediction/${matchId}`), () =>
    client.get(`/api/ai/player/${playerId}/prediction/${matchId}`).then((r) => r.data),
  )

export const getPlayerRisk = (playerId, matchId) => {
  const params = matchId ? { match_id: matchId } : undefined
  return cachedGet(buildCacheKey(`/api/ai/player/${playerId}/risk`, params), () =>
    client
      .get(`/api/ai/player/${playerId}/risk`, { params: params || {} })
      .then((r) => r.data),
  )
}

// Recommendation is a POST (expensive to compute) so it is not cached.
export const recommendTeam = (matchId) =>
  client.post('/api/ai/recommend-team', { match_id: matchId }).then((r) => r.data)

// --- Leaderboard ------------------------------------------------------------
export const getLeaderboard = (matchId) => {
  const params = matchId ? { match_id: matchId } : undefined
  return cachedGet(buildCacheKey('/api/points/leaderboard', params), () =>
    client
      .get('/api/points/leaderboard', { params: params || {} })
      .then((r) => r.data),
  )
}
