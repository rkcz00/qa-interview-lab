import assert from 'node:assert/strict'
import test from 'node:test'
import { createApiClient } from '../src/api/client.ts'
import * as decode from '../src/api/decoders.ts'
import { resolveRoute } from '../src/auth/routing.ts'
import { assessmentDestination, assessmentLocation } from '../src/assessment/routing.ts'
import { practiceDestination, practiceLocation } from '../src/practice/routing.ts'
import { SubmissionStore, PreviewStore, sectionPracticeApi } from '../src/practice/model.ts'
import { sectionStartApi, StartStore } from '../src/assessment/model.ts'
import { progressView } from '../src/progress/model.ts'
import type { PendingPractice, SubmittedPractice } from '../src/api/types.ts'

const scope = { section_id: '2', section_title: 'Раздел' }
const work: PendingPractice = { submission_id: '8', topic_id: '1', task_id: '3', status: 'in_progress', language: 'en', ...scope,
  task: { practice_kind: 'single_correct_answer', source_type: 'python', title: 'Task', prompt: 'Output?', source_text: 'print(2)',
    input_data: '', environment: 'Python 3.14', output_spec: 'stdout', normalization_mode: 'lf_trim_outer_v1', answer_max_length: 5000 } }
const result: SubmittedPractice = { submission_id: '8', topic_id: '1', task_id: '3', task_title: 'Task', status: 'submitted',
  submitted_language: 'en', submitted_at: '2026-12-10T09:00:00Z', result: { verdict: 'correct' }, ...scope }

test('section test/task routes retain their own scope through RU/EN and reject malformed IDs', () => {
  const testPath = assessmentDestination({ kind: 'start', id: '1', sectionId: '2', language: 'en' })
  assert.equal(testPath, '/topics/1/sections/2/test?language=en')
  const route = resolveRoute(testPath.split('?')[0])!
  assert.deepEqual(assessmentLocation(route, 'language=en'), { kind: 'start', id: '1', sectionId: '2', language: 'en' })
  const task = practiceDestination({ kind: 'preview', id: '1', sectionId: '2', taskId: '3', language: 'en' })
  assert.equal(task, '/topics/1/sections/2/practice/3?language=en')
  assert.deepEqual(practiceLocation(resolveRoute(task.split('?')[0])!, 'language=en'), { kind: 'preview', id: '1', sectionId: '2', taskId: '3', language: 'en' })
  assert.equal(practiceLocation('/topics/1/sections/2/practice/%2f', ''), null)
  assert.equal(assessmentLocation('/topics/1/sections/%2f/test', ''), null)
})

test('scoped HTTP writes use CSRF and generation without falling back to topic endpoints', async () => {
  const calls: { path: string; method: string; headers: Headers }[] = []
  const api = createApiClient({ baseUrl: '/api/v1/', origin: 'https://qil.invalid', fetch: async (url, init) => {
    const path = new URL(String(url)).pathname; calls.push({ path, method: init?.method ?? 'GET', headers: new Headers(init?.headers) })
    const payload = path.endsWith('csrf/') ? { csrf_token: 'synthetic-only' } : path.endsWith('completion-progress/') ?
      { progress_generation: '7', overall_completion_progress: 0, topics: [] } : path.endsWith('attempts/') ?
      { attempt_id: '9', topic_id: '1', status: 'in_progress', language: 'en', questions: [], ...scope } : work
    return new Response(JSON.stringify({ data: payload }), { status: path.endsWith('attempts/') || path.endsWith('submissions/') ? 201 : 200, headers: { 'Content-Type': 'application/json' } })
  } })
  await api.assessment.startSection('1', '2', 'en')
  await api.practice.startTask('1', '2', '3', 'en')
  const writes = calls.filter(call => call.method === 'POST')
  assert.deepEqual(writes.map(call => call.path), ['/api/v1/topics/1/sections/2/attempts/', '/api/v1/topics/1/sections/2/practice/3/submissions/'])
  assert(writes.every(call => call.headers.get('X-Progress-Generation') === '7' && call.headers.get('X-CSRFToken') === 'synthetic-only'))
})

test('a late owner-scoped task list is rejected after session invalidation', async () => {
  let release!: (response: Response) => void
  const pending = new Promise<Response>(resolve => { release = resolve })
  const api = createApiClient({ baseUrl: '/api/v1/', origin: 'https://qil.invalid', fetch: async url => {
    const path = new URL(String(url)).pathname
    if (path.endsWith('/practice/')) return pending
    if (path.endsWith('/logout/')) return new Response(null, { status: 204 })
    return new Response(JSON.stringify({ data: { csrf_token: 'synthetic-only' } }), { status: 200, headers: { 'Content-Type': 'application/json' } })
  } })
  const list = api.practice.sectionTasks('1','2','ru')
  await api.auth.logout()
  release(new Response(JSON.stringify({ data: { topic_id:'1',section_id:'2',language:'ru',tasks:[] } }), { status:200,headers:{ 'Content-Type':'application/json' } }))
  await assert.rejects(list, error => error instanceof Error && 'code' in error && error.code === 'progress_reset')
})

test('public section submissions allow only scope metadata and never internal answers/snapshots', () => {
  assert.deepEqual(decode.pendingPractice(work), work)
  assert.deepEqual(decode.submittedPractice(result), result)
  for (const key of ['expected_answer', 'snapshot', 'task_snapshot', 'submitted_answer']) {
    assert.throws(() => decode.pendingPractice({ ...work, [key]: 'private' }), decode.ContractError)
    assert.throws(() => decode.submittedPractice({ ...result, [key]: 'private' }), decode.ContractError)
  }
  assert.throws(() => decode.pendingPractice({ ...work, section_title: undefined }), decode.ContractError)
})

test('section tasks decoder rejects duplicate tasks, foreign scope and unsafe extra fields', () => {
  const task = { topic_id: '1', section_id: '2', task_id: '3', practice_kind: 'single_correct_answer', language: 'ru', title: 'Задача',
    can_start: true, blocked_by: [], normalization_mode: 'lf_exact_v1', answer_max_length: 5000, position: 10, status: 'unattempted', submission_id: null }
  const list = { topic_id: '1', section_id: '2', language: 'ru', tasks: [task] }
  assert.equal(decode.sectionPractice(list).tasks.length, 1)
  assert.throws(() => decode.sectionPractice({ ...list, tasks: [task, task] }), decode.ContractError)
  assert.throws(() => decode.sectionPractice({ ...list, tasks: [{ ...task, section_id: '9' }] }), decode.ContractError)
  assert.throws(() => decode.sectionPractice({ ...list, tasks: [{ ...task, expected_answer: 'private' }] }), decode.ContractError)
})

test('Practice retry creates the same scoped task with an empty answer and retains old result', async () => {
  const api = createApiClient({ baseUrl: '/api/v1/', origin: 'https://qil.invalid' }).practice
  let starts = 0
  api.get = async () => result
  api.start = async () => { throw new Error('Must never call topic start') }
  api.startTask = async (topic, section, task, language) => {
    starts++; assert.deepEqual([topic, section, task, language], ['1', '2', '3', 'en'])
    return { ...work, submission_id: '10' }
  }
  const store = new SubmissionStore(api, '8')
  await store.load('ru')
  const old = store.getSnapshot().item
  await Promise.all([store.restart(), store.restart()])
  assert.equal(starts, 1)
  assert.deepEqual(store.getSnapshot().item, old)
  assert.equal(store.getSnapshot().answer, '')
  assert.deepEqual(store.getSnapshot().nextSubmission, { id: '10', language: 'en' })
})

test('scoped preview double start creates one submission and delete returns to the same task', async () => {
  const api = createApiClient({ baseUrl: '/api/v1/', origin: 'https://qil.invalid' }).practice
  let calls = 0
  api.previewTask = async () => ({ topic_id: '1', section_id: '2', task_id: '3', practice_kind: 'single_correct_answer', language: 'en',
    title: 'Task', can_start: true, blocked_by: [], normalization_mode: 'lf_trim_outer_v1', answer_max_length: 5000 })
  api.startTask = async () => { calls++; return work }
  const preview = new PreviewStore(sectionPracticeApi(api, '2', '3'), '1')
  await preview.load('en'); await Promise.all([preview.start(), preview.start()])
  assert.equal(calls, 1); assert.equal(preview.getSnapshot().submissionId, '8')
  api.get = async () => work; api.delete = async () => {}
  const store = new SubmissionStore(api, '8')
  await store.load('en'); await store.remove(true)
  assert.equal(store.getSnapshot().kind, 'deleted')
  assert.equal(store.getSnapshot().deletedSection, '2')
  assert.equal(store.getSnapshot().deletedTask, '3')
})

test('sectioned progress renders exact server values and per-section component statuses', () => {
  const value = decode.completionProgress({ progress_generation: '1', overall_completion_progress: 13.89, topics: [{
    topic_id: '1', assessment_mode: 'sectioned', article_read_at: null, test: { status: 'failed', best_result: null }, practice: null,
    completion_progress: 13.89, mastered: false, sections: [{ section_id: '2', article_read_at: '2026-12-10T00:00:00Z',
      test: { status: 'failed', best_result: { correct_count: 7, total_count: 15, percentage: 46.67 } }, practice: [{ task_id: '3', status: 'unattempted' }] }],
  }] })
  const view = progressView([{ topic_id: '1', title: 'Python 1' }], value)
  assert.equal(view.percentage, 13.89)
  assert.deepEqual(view.topics[0].sections, value.topics[0].sections)
  assert.equal(view.topics[0].mastered, false)
})

test('scoped start store never accepts another section from the server', async () => {
  const api = createApiClient({ baseUrl: '/api/v1/', origin: 'https://qil.invalid' })
  api.learning.section = async () => ({ topic_id: '1', topic_title: 'Python', language: 'ru', progress_generation: '1', assessment_mode: 'sectioned',
    section: { section_id: '2', position: 10, title: 'Раздел', article_body: 'Текст', read_at: null }, previous_section_id: null, next_section_id: null,
    reading: { total_sections: 1, read_sections: 0, is_read: false, completion_contribution: 0 } })
  api.assessment.startSection = async () => ({ attempt_id: '9', topic_id: '1', status: 'in_progress', language: 'ru', questions: [], section_id: '99', section_title: 'Wrong section' })
  const store = new StartStore(sectionStartApi(api, '2'), '1')
  await store.load('ru'); await store.start()
  assert.equal(store.getSnapshot().kind, 'uncertain')
})

test('a pending selected translation cannot start and ready English sends only one start', async () => {
  let release!: () => void
  const writes: string[] = []
  const store = new StartStore({ learning: { article: async (id,language = 'ru') => {
    if (language === 'en') await new Promise<void>(resolve => { release = resolve })
    return { topic_id: id, title: language, language, article_body: 'Body' }
  } }, assessment: { start: async (id,language) => {
    writes.push(language)
    return { attempt_id: '9', topic_id: id, language, status: 'in_progress', questions: [] }
  } } }, '1')
  await store.load('ru')
  const translating=store.load('en')
  await store.start();assert.deepEqual(writes,[])
  release();await translating
  await Promise.all([store.start(),store.start()])
  assert.deepEqual(writes,['en'])
  assert.equal(store.getSnapshot().kind,'started')
})
