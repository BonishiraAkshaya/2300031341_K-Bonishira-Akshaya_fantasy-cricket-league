/**
 * Centralised HTTP client for the FastAPI backend.
 *
 * - Reads the backend base URL from `VITE_API_BASE_URL` (never hardcoded in
 *   components).
 * - Attaches the JWT to every request.
 * - Normalises backend errors into a single friendly string so pages can show
 *   clean messages (no stack traces or database internals).
 * - On a 401 it clears the token and broadcasts an event so the app can send
 *   the user back to the login screen.
 *
 * The browser only ever talks to FastAPI; it never contacts Supabase directly.
 */
import axios from 'axios'

const BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000'
const TOKEN_KEY = 'fc_token'

export function getToken() {
  return localStorage.getItem(TOKEN_KEY)
}

export function setToken(token) {
  if (token) {
    localStorage.setItem(TOKEN_KEY, token)
  } else {
    localStorage.removeItem(TOKEN_KEY)
  }
}

const client = axios.create({
  baseURL: BASE_URL,
  timeout: 30000,
  headers: { 'Content-Type': 'application/json' },
})

client.interceptors.request.use((config) => {
  const token = getToken()
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

client.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      setToken(null)
      window.dispatchEvent(new Event('fc:unauthorized'))
    }
    return Promise.reject(error)
  },
)

/** Turn any axios error into a short, user-safe message. */
export function normalizeError(error) {
  if (error?.response) {
    const { status, data } = error.response
    const detail = data?.detail
    if (typeof detail === 'string' && detail.trim()) {
      return detail
    }
    // FastAPI validation errors (422) arrive as a list of {loc, msg, type}.
    if (Array.isArray(detail)) {
      const messages = detail
        .map((item) => item?.msg)
        .filter(Boolean)
      if (messages.length) {
        return messages.join('; ')
      }
    }
    if (status === 401) return 'Your session has expired. Please log in again.'
    if (status === 403) return 'You are not allowed to perform this action.'
    if (status === 404) return 'The requested resource was not found.'
    return `Request failed (HTTP ${status}).`
  }
  if (error?.request) {
    return 'Unable to reach the server. Please check the backend is running.'
  }
  return error?.message || 'Something went wrong. Please try again.'
}

export default client
