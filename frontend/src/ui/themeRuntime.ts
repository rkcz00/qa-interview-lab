import { ThemeStore } from './theme.ts'

export const themeStore = new ThemeStore(
  () => window.localStorage,
  id => { document.documentElement.dataset.theme = id },
)

// Restore the preference before mounting any route; page state is never remounted.
export function initializeTheme() { themeStore.restore() }
