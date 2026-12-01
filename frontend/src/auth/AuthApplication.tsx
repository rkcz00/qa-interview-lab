import { useEffect, useRef, useState, useSyncExternalStore } from 'react'
import type { FormEvent } from 'react'
import { api, ApiError } from '../api/index.ts'
import { NavigationLink } from './NavigationLink.tsx'
import type { Navigate } from './NavigationLink.tsx'
import type { AuthRoute } from './routing.ts'
import { authError, firstAuthErrorField, SessionStore } from './session.ts'
import { ru } from './texts.ts'
import { trimEmail, validateForm } from './validation.ts'
import type { FormErrors } from './validation.ts'
import { AppShell } from '../ui/AppShell.tsx'
import { usePageHeadingFocus } from '../ui/usePageHeadingFocus.ts'
import { Button } from '../ui/Button.tsx'
import { Notice } from '../ui/Notice.tsx'
import { LoadingState } from '../ui/LoadingState.tsx'
import { ThemeSelector } from '../ui/ThemeSelector.tsx'

interface Props {
  route: AuthRoute
  navigate: Navigate
  registeredEmail?: string
  onRegistered: (email: string) => void
  onAuthenticated: () => void
}

export default function AuthApplication({ route, navigate, registeredEmail, onRegistered, onAuthenticated }: Props) {
  const [session] = useState(() => new SessionStore(api.auth))
  const state = useSyncExternalStore(session.subscribe, session.getSnapshot)
  const [email, setEmail] = useState(registeredEmail ?? '')
  const [errors, setErrors] = useState<FormErrors>({})
  const [message, setMessage] = useState('')
  const [errorField, setErrorField] = useState<'email' | 'password'>()
  const [pending, setPending] = useState(false)
  const busy = useRef(false)
  const active = useRef(false)
  const emailInput = useRef<HTMLInputElement>(null)
  const passwordInput = useRef<HTMLInputElement>(null)
  const errorBox = useRef<HTMLDivElement>(null)
  const title = usePageHeadingFocus(state.kind !== 'checking', route)
  const mode = route === '/register' ? 'register' : 'login'

  useEffect(() => {
    active.current = true
    void session.restore()
    return () => { active.current = false; session.invalidate() }
  }, [session])

  useEffect(() => {
    if (state.kind === 'authenticated' && route !== '/session') onAuthenticated()
    if (state.kind === 'anonymous' && route === '/session') navigate('/login', true)
  }, [state.kind, route, navigate, onAuthenticated])

  useEffect(() => {
    if (!message || pending) return
    const target = errorField === 'email' ? emailInput.current : errorField === 'password' ? passwordInput.current : errorBox.current
    target?.focus()
  }, [message, errorField, pending, state.kind])

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (busy.current) return
    const password = passwordInput.current?.value ?? ''
    const validation = validateForm(mode, email, password)
    setErrors(validation)
    setMessage('')
    setErrorField(undefined)
    if (validation.email || validation.password) {
      if (validation.email) emailInput.current?.focus()
      else passwordInput.current?.focus()
      return
    }
    busy.current = true
    setPending(true)
    try {
      if (mode === 'register') {
        const account = await api.auth.register(trimEmail(email), password)
        if (active.current) onRegistered(account.email)
      } else {
        await api.auth.login(trimEmail(email), password)
        if (active.current) onAuthenticated()
      }
    } catch (error) {
      if (!active.current) return
      if (error instanceof ApiError && error.code === 'already_authenticated') {
        await session.restore()
      } else {
        setMessage(authError(error, mode))
        setErrorField(firstAuthErrorField(error))
        // An interrupted login may already have created a session. Verify using GET.
        if (mode === 'login' && error instanceof ApiError && error.code === 'network_error') await session.restore()
      }
    } finally {
      if (passwordInput.current) passwordInput.current.value = ''
      busy.current = false
      if (active.current) setPending(false)
    }
  }

  const notice = message ? <Notice id="auth-message" tabIndex={-1} ref={errorBox}>{message}</Notice> : null
  const card = <section className="auth-card" aria-labelledby="auth-title">
        {state.kind === 'checking' && <LoadingState message={ru.checking} />}
        {state.kind === 'error' && <>
          <h1 id="auth-title" tabIndex={-1} ref={title}>{ru.session}</h1>
          <Notice>{ru.sessionError}</Notice>
          <Button variant="secondary" onClick={() => { void session.restore() }}>{ru.retry}</Button>
        </>}
        {state.kind === 'authenticated' && route === '/session' && <>
          <h1 id="auth-title" tabIndex={-1} ref={title}>{ru.session}</h1>
          <p>{ru.signedIn}</p>
          <dl><dt>{ru.sessionEmail}</dt><dd className="session-email">{state.user.email}</dd></dl>
          <p className="help-text">{ru.sessionHelp}</p>
        </>}
        {state.kind === 'anonymous' && route !== '/session' && <>
          <h1 id="auth-title" tabIndex={-1} ref={title}>{mode === 'register' ? ru.register : ru.login}</h1>
          <p>{mode === 'register' ? ru.registerIntro : ru.loginIntro}</p>
          {registeredEmail && mode === 'login' && <Notice tone="success">{ru.registered}</Notice>}
          <p className="help-text">{ru.requiredNote}</p>
          {notice}
          <form noValidate aria-labelledby="auth-title" aria-busy={pending} onSubmit={event => { void submit(event) }}>
            <div className="form-field">
              <label htmlFor="auth-email">{ru.email}</label>
              <input id="auth-email" name="email" type="email" autoComplete="username" inputMode="email"
                required value={email} onChange={event => setEmail(event.target.value)} ref={emailInput}
                disabled={pending} aria-invalid={Boolean(errors.email) || errorField === 'email'}
                aria-describedby={[errors.email ? 'email-error' : '', errorField === 'email' ? 'auth-message' : ''].filter(Boolean).join(' ') || undefined} />
              {errors.email && <p className="field-error" id="email-error">{errors.email}</p>}
            </div>
            <div className="form-field">
              <label htmlFor="auth-password">{ru.password}</label>
              <input id="auth-password" name="password" type="password" required ref={passwordInput}
                autoComplete={mode === 'register' ? 'new-password' : 'current-password'} disabled={pending}
                aria-invalid={Boolean(errors.password) || errorField === 'password'}
                aria-describedby={[mode === 'register' ? 'password-hint' : '', errors.password ? 'password-errors' : '', errorField === 'password' ? 'auth-message' : ''].filter(Boolean).join(' ') || undefined} />
              {mode === 'register' && <p className="help-text" id="password-hint">{ru.passwordHint}</p>}
              {errors.password && <ul className="field-error" id="password-errors">{errors.password.map(error => <li key={error}>{error}</li>)}</ul>}
            </div>
            <Button type="submit" busy={pending}>{pending ? (mode === 'register' ? ru.creating : ru.signingIn) : (mode === 'register' ? ru.registerAction : ru.loginAction)}</Button>
            {pending && <LoadingState message={mode === 'register' ? ru.creating : ru.signingIn} />}
          </form>
          <p className="auth-switch">{mode === 'register' ? ru.haveAccount : ru.noAccount}{' '}
            <NavigationLink to={mode === 'register' ? '/login' : '/register'} navigate={navigate}>
              {mode === 'register' ? ru.loginAction : ru.register}
            </NavigationLink>
          </p>
        </>}
      </section>
  if (route === '/session') return <AppShell navigate={navigate} canLogout={state.kind === 'authenticated'}>{card}</AppShell>
  return <div className="auth-page">
    <header className="auth-brand"><span className="app-brand"><span className="brand-mark" aria-hidden="true">QA</span>{ru.brand}</span>
      <ThemeSelector id="auth-theme" className="auth-theme-selector" />
    </header>
    <main className="auth-shell">
      <section className="auth-introduction" aria-label="О приложении">
        <p className="eyebrow">Подготовка к собеседованию</p>
        <h2>Подготовка к техническим собеседованиям.</h2>
        <p>{ru.intro}</p>
        <ol className="learning-path" aria-label="Маршрут подготовки"><li>Статья</li><li>Тест</li><li>Практика</li></ol>
      </section>
      {card}
    </main>
  </div>
}
