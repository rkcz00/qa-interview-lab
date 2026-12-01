import { useCallback, useEffect, useRef, useState, useSyncExternalStore } from 'react'
import type { ReactNode } from 'react'
import { api } from '../api/index.ts'
import { NavigationLink } from '../auth/NavigationLink.tsx'
import type { Navigate } from '../auth/NavigationLink.tsx'
import { ru } from '../auth/texts.ts'
import { ProgressStore } from '../progress/model.ts'
import { learnerNavigation } from './navigation.ts'
import { LogoutStore } from './logout.ts'
import { Button } from './Button.tsx'
import { Notice } from './Notice.tsx'
import { LoadingState } from './LoadingState.tsx'
import { OverviewContext } from './OverviewContext.tsx'
import { TopicSidebar } from './TopicSidebar.tsx'
import type { Language } from '../api/types.ts'
import { ThemeSelector } from './ThemeSelector.tsx'

interface Props {
  navigate: Navigate
  canLogout: boolean
  className?: string
  topicId?: string | null
  materialLanguage?: Language
  sectionNavigation?: ReactNode
  children: ReactNode
  beforeLogout?: () => boolean
}

export function AppShell({ navigate, canLogout, className = '', topicId, materialLanguage, sectionNavigation, children, beforeLogout }: Props) {
  const [menuOpen, setMenuOpen] = useState(false)
  const pathname = window.location.pathname
  const [logout] = useState(() => new LogoutStore(api.auth))
  const state = useSyncExternalStore(logout.subscribe, logout.getSnapshot)
  const [overview] = useState(() => new ProgressStore(api))
  const summary = useSyncExternalStore(overview.subscribe, overview.getSnapshot)
  const reload = useCallback(() => { void overview.load() }, [overview])
  const errorBox = useRef<HTMLDivElement>(null)
  useEffect(() => () => logout.invalidate(), [logout])
  useEffect(() => { setMenuOpen(false) }, [pathname])
  useEffect(() => { if (state.kind === 'signed_out') navigate('/login', true) }, [state.kind, navigate])
  useEffect(() => { if (state.kind === 'error') errorBox.current?.focus() }, [state.kind])
  useEffect(() => {
    if (!canLogout) return
    reload()
    const refresh = () => { void overview.load(true) }
    const preserveReset = (event: Event) => {
      if (window.location.pathname === '/progress' && overview.ownsReset()) event.preventDefault()
    }
    window.addEventListener('qil-progress-changed', refresh)
    window.addEventListener('qil-progress-invalidated', preserveReset)
    return () => {
      overview.invalidate()
      window.removeEventListener('qil-progress-changed', refresh)
      window.removeEventListener('qil-progress-invalidated', preserveReset)
    }
  }, [canLogout, overview, reload])
  useEffect(() => { if (summary.kind === 'authentication') navigate('/login', true) }, [summary.kind, navigate])
  return <OverviewContext value={{ state: summary, reload, store: overview }}>
    <div className={canLogout ? 'app-shell' : 'app-shell is-checking'}>
      <aside className={`app-rail ${menuOpen ? 'is-expanded' : ''}`} aria-label="Навигация и темы">
        <header className="app-header">
          <NavigationLink to="/" navigate={navigate} className="app-brand"><span className="brand-mark" aria-hidden="true">QA</span>{ru.brand}</NavigationLink>
          <Button variant="secondary" className="shell-menu-toggle" aria-expanded={menuOpen}
            aria-controls={'learner-navigation app-theme-selector' + (canLogout ? ' topic-menu' : '')}
            onClick={() => setMenuOpen(!menuOpen)}>Меню</Button>
          <ThemeSelector id="app-theme" className="shell-theme-selector" />
        </header>
        <nav id="learner-navigation" className="app-nav" aria-label="Основная навигация">
          {learnerNavigation(window.location.pathname).map(item =>
            <NavigationLink key={item.to} to={item.to} navigate={navigate} current={item.current}>{item.label}</NavigationLink>)}
        </nav>
        {canLogout && <TopicSidebar navigate={navigate} topicId={topicId} materialLanguage={materialLanguage} sectionNavigation={sectionNavigation} />}
        {canLogout && <div className="rail-footer"><Button variant="secondary" busy={state.kind === 'pending'} onClick={() => { if (!beforeLogout || beforeLogout()) void logout.logout() }}>
            {state.kind === 'pending' ? ru.signingOut : ru.logout}
          </Button></div>}
      </aside>
        <main className={`app-content learning-shell ${className}`.trim()}>
          {state.kind === 'pending' && <LoadingState message={ru.signingOut} />}
          {state.kind === 'error' && <Notice tabIndex={-1} ref={errorBox}>{state.message}</Notice>}
          {children}
        </main>
    </div>
  </OverviewContext>
}
