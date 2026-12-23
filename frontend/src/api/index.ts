import { createApiClient } from './client.ts'

export { ApiError, createApiClient } from './client.ts'
export type { ApiClient, ApiClientOptions } from './client.ts'
export type * from './types.ts'

export const api = createApiClient({
  baseUrl: import.meta.env.VITE_API_BASE_URL ?? '/api/v1/',
  origin: window.location.origin,
  onTopicMoved: (previous, current) => {
    const { pathname, search, hash } = window.location
    // Ignore stale responses after navigation. Never follow a server-supplied URL.
    if (pathname.split('/')[1] === 'topics' && pathname.split('/')[2] === previous) {
      window.location.replace(pathname.replace('/topics/' + previous, '/topics/' + current) + search + hash)
    }
  },
  onProgressScopeInvalidated: () => window.dispatchEvent(new Event('qil-reading-invalidated')),
  onProgressReset: reason => {
    // A changed session always discards the previous owner's display.
    if (reason === 'session') { window.location.replace('/login'); return }
    // Only an active reset controller may retain its frozen read-only display.
    const unhandled = window.dispatchEvent(new Event('qil-progress-invalidated', { cancelable: true }))
    if (unhandled) window.location.replace('/progress')
  },
})
