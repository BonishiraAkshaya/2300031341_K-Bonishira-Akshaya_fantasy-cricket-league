/**
 * Lightweight in-memory cache + in-flight request deduplication.
 *
 * Used ONLY for safe read-only (GET) requests. It gives the app two things:
 *
 *   1. In-flight deduplication -- if two components request the same URL at the
 *      same time, the second call reuses the first call's Promise instead of
 *      firing a duplicate network request.
 *   2. A short-lived result cache -- re-navigating to a page within the TTL
 *      reuses data already fetched instead of hitting the backend again.
 *
 * Mutations (POST/PUT/DELETE) are never cached; the API layer calls
 * `invalidate()` after a successful mutation to drop stale reads.
 *
 * This is deliberately tiny (no dependencies) and lives entirely in memory, so
 * it never leaks data across reloads and requires no backend changes.
 */

// How long a cached GET result stays fresh. Kept short so data does not go
// noticeably stale while still eliminating repeated requests during navigation.
const DEFAULT_TTL_MS = 45_000

/** key -> { data, expiresAt } */
const store = new Map()
/** key -> Promise for a request that is currently in flight */
const inFlight = new Map()

/**
 * Build a stable cache key from a URL and an optional params object.
 * Params are sorted so `{a:1,b:2}` and `{b:2,a:1}` map to the same entry.
 */
export function buildCacheKey(url, params) {
  if (!params) return url
  const keys = Object.keys(params).filter((k) => params[k] !== undefined)
  if (keys.length === 0) return url
  const query = keys
    .sort()
    .map((k) => `${k}=${params[k]}`)
    .join('&')
  return `${url}?${query}`
}

/** Return a cached value if present and not expired, otherwise `undefined`. */
export function readCache(key) {
  const entry = store.get(key)
  if (!entry) return undefined
  if (entry.expiresAt <= Date.now()) {
    store.delete(key)
    return undefined
  }
  return entry.data
}

/**
 * Run a GET through the cache + dedupe pipeline.
 *
 * @param {string} key     stable cache key (see buildCacheKey)
 * @param {Function} fetcher  () => Promise<data>
 * @param {number} ttl     cache lifetime in ms
 */
export function cachedGet(key, fetcher, ttl = DEFAULT_TTL_MS) {
  const cached = readCache(key)
  if (cached !== undefined) return Promise.resolve(cached)

  // Reuse an identical request that is already in flight.
  if (inFlight.has(key)) return inFlight.get(key)

  const promise = fetcher()
    .then((data) => {
      store.set(key, { data, expiresAt: Date.now() + ttl })
      return data
    })
    .finally(() => {
      inFlight.delete(key)
    })

  inFlight.set(key, promise)
  return promise
}

/** Drop every cached entry whose key starts with `prefix`. */
export function invalidate(prefix) {
  for (const key of Array.from(store.keys())) {
    if (key.startsWith(prefix)) store.delete(key)
  }
}

/** Drop the entire cache (used on logout so the next user starts clean). */
export function invalidateAll() {
  store.clear()
}
