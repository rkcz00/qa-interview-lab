import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import test from 'node:test'
import { ThemeStore, isTheme, themeChoices, themeStorageKey } from '../src/ui/theme.ts'
import type { ThemeId } from '../src/ui/theme.ts'

function fixture(saved: string | null = null) {
  const writes: [string, string][] = [], applied: ThemeId[] = []
  const storage = { getItem: (key: string) => { assert.equal(key, themeStorageKey); return saved },
    setItem: (key: string, value: string) => { writes.push([key, value]); saved = value } }
  return { store: new ThemeStore(() => storage, id => applied.push(id)), storage, writes, applied }
}

test('three named themes default to neutral without persisting any other data', () => {
  const { store, writes, applied } = fixture()
  store.restore()
  assert.deepEqual(themeChoices.map(t => t.label), ['Нейтральная', 'Светлая', 'Тёмная'])
  assert.deepEqual(store.getSnapshot(), { id: 'neutral', storageAvailable: true })
  assert.deepEqual(writes, [])
  assert.deepEqual(applied, ['neutral'])
})

for (const id of ['neutral', 'light', 'dark'] as const) test(`restore ${id} before routes mount`, () => {
  const { store, applied, writes } = fixture(id)
  store.restore()
  assert.equal(store.getSnapshot().id, id)
  assert.deepEqual(applied, [id])
  assert.deepEqual(writes, [])
})

for (const invalid of ['system', 'DARK', '', '{"theme":"dark"}', '<script>', 'en']) test(`invalid stored preference ${invalid} falls back to neutral`, () => {
  const { store } = fixture(invalid)
  store.restore()
  assert.equal(store.getSnapshot().id, 'neutral')
  assert.equal(isTheme(invalid), false)
})

test('selection applies immediately, stores only an ID, survives recreation and does not repeat writes', () => {
  const { store, storage, applied, writes } = fixture()
  let notifications = 0
  const unsubscribe = store.subscribe(() => notifications++)
  store.restore()
  store.choose('dark')
  store.choose('dark')
  assert.deepEqual(writes, [[themeStorageKey, 'dark']])
  assert.deepEqual(applied, ['neutral', 'dark'])
  assert.equal(notifications, 1)
  const reloaded = new ThemeStore(() => storage, () => {})
  reloaded.restore()
  assert.equal(reloaded.getSnapshot().id, 'dark')
  store.choose('en')
  assert.equal(store.getSnapshot().id, 'dark')
  unsubscribe()
  store.choose('light')
  assert.equal(notifications, 1)
})

for (const failure of ['getter', 'read', 'write'] as const) test(`unavailable storage (${failure}) keeps the app neutral without exposing exception data`, () => {
  const storage = { getItem: () => { if (failure === 'read') throw new Error('synthetic-sensitive-detail'); return null },
    setItem: () => { throw new Error('synthetic-sensitive-detail') } }
  const applied: ThemeId[] = []
  const store = new ThemeStore(() => { if (failure === 'getter') throw new Error('synthetic-sensitive-detail'); return storage }, id => applied.push(id))
  store.restore()
  store.choose('dark')
  assert.deepEqual(store.getSnapshot(), { id: 'neutral', storageAvailable: false })
  assert.equal(applied.at(-1), 'neutral')
  assert.doesNotMatch(JSON.stringify(store.getSnapshot()), /synthetic-sensitive-detail/)
})

const tokens = readFileSync(new URL('../src/tokens.css', import.meta.url), 'utf8')
const overrides = readFileSync(new URL('../src/themes.css', import.meta.url), 'utf8')
const palette = (source: string) => new Map([...source.matchAll(/(--[\w-]+):\s*([^;]+);/g)].map(m => [m[1], m[2].trim()]))
const defaults = palette(tokens)

function luminance(hex: string) {
  assert.match(hex, /^#[\da-f]{6}$/i)
  const c = [1, 3, 5].map(i => {
    const value = parseInt(hex.slice(i, i + 2), 16) / 255
    return value <= .04045 ? value / 12.92 : ((value + .055) / 1.055) ** 2.4
  })
  return c[0] * .2126 + c[1] * .7152 + c[2] * .0722
}

for (const theme of themeChoices) {
  const match = overrides.match(new RegExp(":root\\[data-theme='" + theme.id + "'\\] \\{([^}]+)\\}"))
  const colors = new Map([...defaults, ...palette(match?.[1] ?? '')])
  test(`${theme.id} only overrides colors and color-scheme; neutral remains the approved palette`, () => {
    if (theme.id === 'neutral') {
      assert.equal(match, null)
      assert.equal(colors.get('--color-page'), '#f5f7fa')
      assert.equal(colors.get('--color-text'), '#2d353d')
      assert.equal(colors.get('--color-accent'), '#356b78')
    } else {
      assert.ok(match)
      for (const key of palette(match[1]).keys()) assert.ok(key.startsWith('--color-') || key === '--theme-color-scheme')
    }
    assert.equal(colors.get('--font-article-family'), "'Roboto', Arial, sans-serif")
    assert.equal(colors.get('--line-reading'), '1.6')
    assert.equal(colors.get('--measure-reading'), '63.875rem')
    assert.notEqual(colors.get('--color-page'), '#000000')
  })
  for (const [fg, bg, minimum] of [
    ['text', 'page', 4.5], ['text', 'surface', 4.5], ['text', 'accent-soft', 4.5],
    ['muted', 'page', 4.5], ['muted', 'surface', 4.5], ['muted', 'disabled', 4.5],
    ['link', 'page', 4.5], ['link', 'surface', 4.5], ['link-hover', 'page', 4.5],
    ['accent', 'accent-soft', 4.5], ['on-accent', 'accent', 4.5], ['on-accent', 'accent-hover', 4.5],
    ['disabled-text', 'disabled', 4.5], ['code-text', 'code', 4.5],
    ['inline-text', 'inline-bg', 4.5], ['inline-border', 'inline-bg', 3],
    ['error', 'page', 4.5], ['error', 'error-bg', 4.5], ['success', 'page', 4.5], ['success', 'success-bg', 4.5],
    ['warning', 'warning-bg', 4.5], ['focus', 'page', 3], ['focus', 'surface', 3],
    ['control-border', 'page', 3], ['control-border', 'surface', 3],
  ] as const) test(`${theme.id} contrast ${fg}/${bg} >= ${minimum}`, () => {
    const a = luminance(colors.get('--color-' + fg)!), b = luminance(colors.get('--color-' + bg)!)
    assert.ok((Math.max(a, b) + .05) / (Math.min(a, b) + .05) >= minimum)
  })
}
