export const routes = ['/', '/register', '/login', '/session'] as const
export type AuthRoute = Exclude<typeof routes[number], '/'>
export type LearningRoute = '/topics' | `/topics/${string}`
export type AssessmentRoute = `/topics/${string}/test` | `/attempts/${string}`
export type PracticeRoute = `/topics/${string}/practice` | `/topics/${string}/sections/${string}/practice/${string}` | `/practice-submissions/${string}`
export type Route = typeof routes[number] | LearningRoute | AssessmentRoute | PracticeRoute | '/progress'
export type Destination = Route | `${LearningRoute | AssessmentRoute | PracticeRoute}?language=ru` | `${LearningRoute | AssessmentRoute | PracticeRoute}?language=en` |
  `${LearningRoute}#section-${string}` | `${LearningRoute}?language=ru#section-${string}` | `${LearningRoute}?language=en#section-${string}`
export function resolveRoute(pathname: string): Route | null {
  if (pathname === '/progress') return '/progress'
  if (/^\/topics\/[^/?#]+(?:\/sections\/[^/?#]+\/practice\/[^/?#]+|\/practice)$/u.test(pathname) || /^\/practice-submissions\/[^/?#]+$/u.test(pathname)) return pathname as PracticeRoute
  if (/^\/topics\/[^/?#]+(?:\/sections\/[^/?#]+)?\/test$/u.test(pathname) || /^\/attempts\/[^/?#]+$/u.test(pathname)) return pathname as AssessmentRoute
  if (pathname === '/topics' || /^\/topics\/[^/?#]+(?:\/sections\/[^/?#]+)?$/u.test(pathname)) return pathname as LearningRoute
  return routes.find(route => route === pathname) ?? null
}
