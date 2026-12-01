/**
 * Typed-ish wrappers around every backend endpoint the UI uses.
 *
 * Keeping all URLs here (instead of inside components) means the API surface is
 * defined once and easy to audit. Every function returns the response `data`.
 */
import client from './client'

// --- Auth -------------------------------------------------------------------
export const register = (payload) =>
  client.post('/api/auth/register', payload).then((r) => r.data)

export const login = (email, password) =>
  client.post('/api/auth/login', { email, password }).then((r) => r.data)

export const getMe = () => client.get('/api/auth/me').then((r) => r.data)

// --- Config (fantasy rules from the backend) --------------------------------
export const getConfig = () => client.get('/api/config').then((r) => r.data)

// --- Matches ----------------------------------------------------------------
export const listMatches = (status) =>
  client
    .get('/api/matches', { params: status ? { status } : {} })
    .then((r) => r.data)

export const getMatch = (matchId) =>
  client.get(`/api/matches/${matchId}`).then((r) => r.data)

// --- Players ----------------------------------------------------------------
export const listPlayers = (params = {}) =>
  client.get('/api/players', { params }).then((r) => r.data)

export const getPlayer = (playerId) =>
  client.get(`/api/players/${playerId}`).then((r) => r.data)

export const getPlayerPerformance = (playerId) =>
  client.get(`/api/players/${playerId}/performance`).then((r) => r.data)

// --- Teams ------------------------------------------------------------------
export const listMyTeams = () => client.get('/api/teams').then((r) => r.data)

export const getTeam = (teamId) =>
  client.get(`/api/teams/${teamId}`).then((r) => r.data)

export const validateTeam = (teamId) =>
  client.get(`/api/teams/${teamId}/validate`).then((r) => r.data)

export const createTeam = (payload) =>
  client.post('/api/teams', payload).then((r) => r.data)

export const addTeamPlayer = (teamId, playerId) =>
  client.post(`/api/teams/${teamId}/players`, { player_id: playerId }).then((r) => r.data)

export const removeTeamPlayer = (teamId, playerId) =>
  client.delete(`/api/teams/${teamId}/players/${playerId}`).then((r) => r.data)

export const setCaptain = (teamId, playerId) =>
  client.put(`/api/teams/${teamId}/captain`, { player_id: playerId }).then((r) => r.data)

export const setViceCaptain = (teamId, playerId) =>
  client.put(`/api/teams/${teamId}/vice-captain`, { player_id: playerId }).then((r) => r.data)

// --- AI ---------------------------------------------------------------------
export const predictPlayer = (playerId, matchId) =>
  client
    .post('/api/ai/predict-player', { player_id: playerId, match_id: matchId })
    .then((r) => r.data)

export const getPrediction = (playerId, matchId) =>
  client
    .get(`/api/ai/player/${playerId}/prediction/${matchId}`)
    .then((r) => r.data)

export const getPlayerRisk = (playerId, matchId) =>
  client
    .get(`/api/ai/player/${playerId}/risk`, {
      params: matchId ? { match_id: matchId } : {},
    })
    .then((r) => r.data)

export const recommendTeam = (matchId) =>
  client.post('/api/ai/recommend-team', { match_id: matchId }).then((r) => r.data)

// --- Leaderboard ------------------------------------------------------------
export const getLeaderboard = (matchId) =>
  client
    .get('/api/points/leaderboard', {
      params: matchId ? { match_id: matchId } : {},
    })
    .then((r) => r.data)
