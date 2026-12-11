import { useEffect, useState } from 'react'
import { api } from '../api/index.ts'
import type { Language, SectionPractice } from '../api/types.ts'
import { NavigationLink } from '../auth/NavigationLink.tsx'
import type { Navigate } from '../auth/NavigationLink.tsx'
import { Button } from '../ui/Button.tsx'
import { LoadingState } from '../ui/LoadingState.tsx'
import { Notice } from '../ui/Notice.tsx'
import { practiceDestination } from './routing.ts'
import { practiceFailure } from './model.ts'

export function SectionPracticeList({ topicId, sectionId, language, navigate, expired, refreshKey = '' }:
  { topicId: string; sectionId: string; language: Language; navigate: Navigate; expired: () => void; refreshKey?: string }) {
  const [state, setState] = useState<{ value?: SectionPractice; error?: boolean }>({})
  const [retry, setRetry] = useState(0)
  useEffect(() => {
    let active = true
    setState({})
    void api.practice.sectionTasks(topicId, sectionId, language).then(value => {
      if (value.topic_id !== topicId || value.section_id !== sectionId || value.language !== language) throw new Error('Unexpected section task list')
      if (active) setState({ value })
    }).catch(error => { if (!active) return; if (practiceFailure(error) === 'authentication') expired(); else setState({ error: true }) })
    return () => { active = false }
  }, [topicId, sectionId, language, refreshKey, retry, expired])
  const value = state.value?.topic_id === topicId && state.value.section_id === sectionId && state.value.language === language ? state.value : undefined
  return <section className="learning-stage section-practice" aria-label="Практика раздела">
    <h2>Практика раздела</h2>
    {!value && !state.error && <LoadingState message="Загружаем задачи…" />}
    {state.error && <><Notice>Не удалось загрузить задачи. Повторите проверку.</Notice><Button variant="secondary" onClick={() => setRetry(value => value + 1)}>Повторить</Button></>}
    {value && (value.tasks.length ? <ol className="section-task-list">{value.tasks.map(task => <li key={task.task_id}>
      <h3 lang={language}>{task.title}</h3>
      <p>{task.status === 'passed' ? 'Успешно' : task.status === 'failed' ? 'Неуспешно' : 'Не пройдено'}</p>
      {!task.can_start && <p className="help-text">{task.blocked_by.includes('article_not_read') ? 'Сначала прочитайте этот раздел.' : 'Сначала отправьте тест этого раздела.'}</p>}
      <NavigationLink className="ui-button ui-button--primary" to={practiceDestination({ kind: 'preview', id: topicId, sectionId, taskId: task.task_id, language })} navigate={navigate}>Открыть задачу</NavigationLink>
      {task.submission_id && <NavigationLink to={practiceDestination({ kind: 'submission', id: task.submission_id, language })} navigate={navigate}>Моя работа</NavigationLink>}
    </li>)}</ol> : <p>В этом разделе нет практических задач.</p>)}
  </section>
}
