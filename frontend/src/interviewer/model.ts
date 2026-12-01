import { ApiError } from '../api/client.ts'
import type { ApiClient } from '../api/client.ts'
import type { InterviewerQuestions, Language } from '../api/types.ts'

export function numberedQuestions(data: InterviewerQuestions): string {
  return data.title + '\n\n' + data.questions.map((question, index) => `${index + 1}. ${question.text}`).join('\n\n')
}

export interface InterviewerState {
  kind: 'loading' | 'ready' | 'error' | 'authentication' | 'not_found'
  language: Language
  data: InterviewerQuestions | null
  copying: boolean
  copied: boolean
  manualText: string | null
}

export class InterviewerStore {
  #state: InterviewerState = { kind: 'loading', language: 'ru', data: null, copying: false, copied: false, manualText: null }
  #listeners = new Set<() => void>()
  #generation = 0
  #api: Pick<ApiClient['learning'], 'interviewerQuestions'>
  #topicId: string
  constructor(api: Pick<ApiClient['learning'], 'interviewerQuestions'>, topicId: string) { this.#api = api; this.#topicId = topicId }
  getSnapshot = () => this.#state
  subscribe = (listener: () => void) => { this.#listeners.add(listener); return () => { this.#listeners.delete(listener) } }
  #publish(state: InterviewerState) { this.#state = state; for (const listener of this.#listeners) listener() }
  invalidate = () => {
    this.#generation++
    this.#publish({ kind: 'loading', language: 'ru', data: null, copying: false, copied: false, manualText: null })
  }
  async load(language: Language) {
    if (this.#state.copying) return
    const generation = ++this.#generation
    this.#publish({ ...this.#state, kind: 'loading', language, copying: false, copied: false, manualText: null })
    try {
      const data = await this.#api.interviewerQuestions(this.#topicId, language)
      if (generation !== this.#generation) return
      if (data.topic_id !== this.#topicId || data.language !== language) throw new Error('Unexpected public content identity')
      this.#publish({ kind: 'ready', language, data, copying: false, copied: false, manualText: null })
    } catch (error) {
      if (generation !== this.#generation) return
      const kind = error instanceof ApiError && error.code === 'authentication_required' ? 'authentication' :
        error instanceof ApiError && error.status === 404 ? 'not_found' : 'error'
      this.#publish({ ...this.#state, kind, data: kind === 'error' ? this.#state.data : null, copying: false, copied: false, manualText: null })
    }
  }
  async copy(writeText: (value: string) => Promise<void>) {
    const state = this.#state
    if (state.kind !== 'ready' || state.copying || !state.data?.questions.length) return
    const generation = this.#generation
    const value = numberedQuestions(state.data)
    this.#publish({ ...state, copying: true, copied: false, manualText: null })
    try {
      await writeText(value)
      if (generation === this.#generation) this.#publish({ ...state, copying: false, copied: true, manualText: null })
    } catch {
      if (generation === this.#generation) this.#publish({ ...state, copying: false, copied: false, manualText: value })
    }
  }
}
