import { useEffect, useState, useSyncExternalStore } from 'react'
import { api } from '../api/index.ts'
import type { Language } from '../api/types.ts'
import { NavigationLink } from '../auth/NavigationLink.tsx'
import type { Navigate } from '../auth/NavigationLink.tsx'
import { PreviewStore } from './model.ts'
import { practiceDestination } from './routing.ts'
import { practiceRu as text } from './texts.ts'
import { practiceCollection } from './collection.ts'

export function PracticeEntry({ topicId, language, navigate, refreshKey, expired }: {
  topicId: string; language: Language; navigate: Navigate; refreshKey?: string; expired: () => void
}) {
  const [store] = useState(() => new PreviewStore(api.practice, topicId))
  const state = useSyncExternalStore(store.subscribe, store.getSnapshot)
  useEffect(() => { void store.load(language) }, [store, language, refreshKey])
  useEffect(() => () => store.invalidate(), [store])
  useEffect(() => { if (state.kind === 'authentication') expired() }, [state.kind, expired])
  const { tasks } = practiceCollection(state.preview)
  if (state.kind !== 'ready' || tasks.length === 0) return null
  return <section className="learning-card practice-entry" aria-label={text.title}>
    {state.kind === 'ready' && <>
      <h2>{text.title}</h2>
      <ul className="practice-task-list" aria-label={text.tasks}>{tasks.map(task => <li key={task.task_id} data-task-id={task.task_id}>
        <NavigationLink className="ui-button ui-button--secondary" to={practiceDestination({ kind: 'preview', id: task.topic_id, language })} navigate={navigate}>{text.entry}</NavigationLink>
      </li>)}</ul>
    </>}
  </section>
}
