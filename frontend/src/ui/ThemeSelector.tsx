import { useSyncExternalStore } from 'react'
import { themeChoices } from './theme.ts'
import { themeStore } from './themeRuntime.ts'

export function ThemeSelector({ id, className = '' }: { id: string; className?: string }) {
  const state = useSyncExternalStore(themeStore.subscribe, themeStore.getSnapshot)
  return <div id={id + '-selector'} className={'theme-selector ' + className}>
    <label htmlFor={id}>Тема оформления</label>
    <select id={id} value={state.id} disabled={!state.storageAvailable}
      aria-describedby={!state.storageAvailable ? id + '-hint' : undefined}
      onChange={event => themeStore.choose(event.target.value)}>
      {themeChoices.map(theme => <option key={theme.id} value={theme.id}>{theme.label}</option>)}
    </select>
    {!state.storageAvailable && <p className="help-text" id={id + '-hint'} role="status">
      Хранилище настроек недоступно. Используется нейтральная тема.
    </p>}
  </div>
}
