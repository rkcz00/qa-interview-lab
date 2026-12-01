import { useEffect, useRef, useState, useSyncExternalStore } from 'react'
import { api } from '../api/index.ts'
import type { Language } from '../api/types.ts'
import { Button } from '../ui/Button.tsx'
import { LanguageSelector } from '../ui/LanguageSelector.tsx'
import { LoadingState } from '../ui/LoadingState.tsx'
import { Notice } from '../ui/Notice.tsx'
import { InterviewerStore } from './model.ts'
import { interviewerRu as text } from './texts.ts'

interface Props {
  topicId: string
  language: Language
  expanded: boolean
  choose: (language: Language) => void
  expand: (expanded: boolean) => void
  expired: () => void
}

export function InterviewerQuestionsBlock({ topicId, language, expanded, choose, expand, expired }: Props) {
  const [store] = useState(() => new InterviewerStore(api.learning, topicId))
  const state = useSyncExternalStore(store.subscribe, store.getSnapshot)
  const manual = useRef<HTMLTextAreaElement>(null)
  useEffect(() => { void store.load(language) }, [store, language])
  useEffect(() => () => store.invalidate(), [store])
  useEffect(() => { if (state.kind === 'authentication') expired() }, [state.kind, expired])
  useEffect(() => { if (state.manualText) { manual.current?.focus(); manual.current?.select() } }, [state.manualText])
  if (state.kind === 'authentication' || state.kind === 'not_found' || state.kind === 'loading' && !state.data ||
      state.kind === 'ready' && !state.data?.questions.length) return null
  const ready = state.kind === 'ready' && state.data?.language === language
  return <section className="learning-stage interviewer-block" aria-labelledby="interviewer-heading">
    <h2 id="interviewer-heading">{text.title}</h2>
    <details open={expanded} onToggle={event => expand(event.currentTarget.open)}>
      <summary>{expanded ? text.hide : text.show}</summary>
      <p className="help-text interviewer-intro">{text.intro}</p>
      <LanguageSelector name="interviewer-language" legend={text.language} language={language} disabled={state.copying} choose={choose} />
      {state.kind === 'error' && <><Notice>{text.failure}</Notice><Button variant="secondary" onClick={() => { void store.load(language) }}>{text.retry}</Button></>}
      {state.kind !== 'error' && !ready && <LoadingState message={text.loading} />}
      {ready && state.data && <>
        <ol className="interviewer-list" lang={language}>{state.data.questions.map(question => <li key={question.question_id}>{question.text}</li>)}</ol>
        <Button busy={state.copying} onClick={() => { void store.copy(value => navigator.clipboard.writeText(value)) }}>
          {state.copying ? text.copying : text.copy}
        </Button>
        {state.copied && <Notice tone="success">{text.copied}</Notice>}
        {state.manualText && <div className="interviewer-manual">
          <Notice tone="info" id="interviewer-manual-note">{text.manual}</Notice>
          <label htmlFor="interviewer-copy-text">{text.manualLabel}</label>
          <textarea id="interviewer-copy-text" ref={manual} value={state.manualText} readOnly rows={8} spellCheck={false} lang={language}
            aria-describedby="interviewer-manual-note" />
          <Button variant="secondary" onClick={() => { manual.current?.focus(); manual.current?.select() }}>{text.select}</Button>
        </div>}
      </>}
    </details>
  </section>
}
