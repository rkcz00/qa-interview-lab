export const themeStorageKey = 'qil-ui-theme'
export const themeChoices = [
  { id: 'neutral', label: 'Нейтральная' },
  { id: 'light', label: 'Светлая' },
  { id: 'dark', label: 'Тёмная' },
] as const

export type ThemeId = typeof themeChoices[number]['id']
type ThemeStorage = Pick<Storage, 'getItem' | 'setItem'>
export interface ThemeState { id: ThemeId; storageAvailable: boolean }

export function isTheme(value: unknown): value is ThemeId {
  return themeChoices.some(theme => theme.id === value)
}

export class ThemeStore {
  #state: ThemeState = { id: 'neutral', storageAvailable: true }
  #listeners = new Set<() => void>()
  #storage: () => ThemeStorage
  #apply: (id: ThemeId) => void
  constructor(storage: () => ThemeStorage, apply: (id: ThemeId) => void) {
    this.#storage = storage
    this.#apply = apply
  }
  getSnapshot = () => this.#state
  subscribe = (listener: () => void) => { this.#listeners.add(listener); return () => { this.#listeners.delete(listener) } }
  #publish(id: ThemeId, storageAvailable: boolean) {
    this.#apply(id)
    if (this.#state.id === id && this.#state.storageAvailable === storageAvailable) return
    this.#state = { id, storageAvailable }
    for (const listener of this.#listeners) listener()
  }
  restore = () => {
    try {
      const saved = this.#storage().getItem(themeStorageKey)
      this.#publish(isTheme(saved) ? saved : 'neutral', true)
    } catch { this.#publish('neutral', false) }
  }
  choose = (value: string) => {
    if (!isTheme(value) || !this.#state.storageAvailable || this.#state.id === value) return
    try {
      this.#storage().setItem(themeStorageKey, value)
      this.#publish(value, true)
    } catch { this.#publish('neutral', false) }
  }
}
