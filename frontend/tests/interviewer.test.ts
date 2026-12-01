import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import test from 'node:test'
import { ApiError, createApiClient } from '../src/api/client.ts'
import { ContractError, interviewerQuestions } from '../src/api/decoders.ts'
import type { InterviewerQuestions, Language } from '../src/api/types.ts'
import { InterviewerStore, numberedQuestions } from '../src/interviewer/model.ts'

const examples = JSON.parse(readFileSync(new URL('../../tests/fixtures/interviewer_questions.json', import.meta.url), 'utf8')).questions as
  { position: number; translations: Record<Language, string> }[]
function data(language: Language = 'ru', count = 3): InterviewerQuestions {
  return { topic_id: '12', title: language === 'ru' ? 'Основы тестирования' : 'Testing foundations', language,
    questions: examples.slice(0, count).map((question, index) => ({ question_id: String(index + 1), position: question.position, text: question.translations[language] }))
      .sort((a, b) => a.position - b.position || Number(a.question_id) - Number(b.question_id)) }
}
function deferred<T>() {
  let resolve!: (value: T) => void
  const promise = new Promise<T>(done => { resolve = done })
  return { promise, resolve }
}

for (const count of [0, 1, 3]) test(`public decoder accepts ${count} ordered oral questions with no assessment fields`, () => {
  assert.deepEqual(interviewerQuestions(data('ru', count)), data('ru', count))
})

for (const language of ['ru', 'en'] as const) test(`oral GET uses exact ${language} query, credentials and no CSRF or write`, async () => {
  const calls: { url: string; init?: RequestInit }[] = []
  const api = createApiClient({ baseUrl: '/api/v1/', origin: 'http://127.0.0.1:5173', fetch: async (input, init) => {
    calls.push({ url: String(input), init })
    return new Response(JSON.stringify({ data: data(language) }), { headers: { 'Content-Type': 'application/json' } })
  } })
  assert.deepEqual(await api.learning.interviewerQuestions('12', language), data(language))
  assert.equal(calls.length, 1)
  assert.equal(calls[0].url, 'http://127.0.0.1:5173/api/v1/topics/12/interviewer-questions/?language=' + language)
  assert.equal(calls[0].init?.method ?? 'GET', 'GET')
  assert.equal(calls[0].init?.credentials, 'include')
  assert.equal(calls[0].init?.body, undefined)
  assert.equal(new Headers(calls[0].init?.headers).has('X-CSRFToken'), false)
})

for (const field of ['revision', 'snapshot', 'expected_answer', 'is_correct', 'server_key', 'password', 'session_id', 'user_id']) {
  test(`oral decoder rejects private field ${field} at every level`, () => {
    assert.throws(() => interviewerQuestions({ ...data(), [field]: 'synthetic-private-value' }), ContractError)
    assert.throws(() => interviewerQuestions({ ...data(), questions: [{ ...data().questions[0], [field]: 'synthetic-private-value' }] }), ContractError)
  })
}

test('duplicate IDs, unstable ties, unsupported language and incomplete oral text are rejected', () => {
  for (const invalid of [
    { ...data(), language: 'de' }, { ...data(), title: '  ' },
    { ...data(), questions: [...data().questions].reverse() },
    { ...data(), questions: [data().questions[0], data().questions[0]] },
    ...[{ position: 0 }, { position: 1.5 }, { question_id: '0' }, { question_id: '9223372036854775808' }, { text: '' }, { text: ' \n' }]
      .map(change => ({ ...data(), questions: [{ ...data().questions[0], ...change }] })),
  ]) assert.throws(() => interviewerQuestions(invalid), ContractError)
})

for (const [status, code] of [[400, 'validation_error'], [403, 'authentication_required'], [404, 'not_found']] as const) {
  test(`oral ${status} uses the shared safe ApiError contract`, async () => {
    const api = createApiClient({ baseUrl: '/api/v1/', origin: 'http://127.0.0.1:5173', fetch: async () =>
      new Response(JSON.stringify({ error: { code, message: 'Safe error.' } }), { status, headers: { 'Content-Type': 'application/json' } }) })
    await assert.rejects(api.learning.interviewerQuestions('12'), error => error instanceof ApiError && error.status === status && error.code === code)
  })
}

test('plain numbered copy contains only the chosen title and verbatim oral questions', () => {
  const value = data('en')
  assert.equal(numberedQuestions(value), value.title + '\n\n1. ' + value.questions[0].text + '\n\n2. ' + value.questions[1].text + '\n\n3. ' + value.questions[2].text)
  assert.equal(numberedQuestions(data('ru', 1)), data('ru', 1).title + '\n\n1. ' + data('ru', 1).questions[0].text)
  assert.doesNotMatch(numberedQuestions(value), /question_id|position|expected_answer|snapshot/u)
})

test('loading 0/1/many never copies or writes progress; empty list cannot be copied', async () => {
  let copied = 0
  for (const count of [0, 1, 3]) {
    const store = new InterviewerStore({ interviewerQuestions: async () => data('ru', count) }, '12')
    await store.load('ru')
    assert.equal(store.getSnapshot().kind, 'ready')
    assert.equal(store.getSnapshot().copied, false)
    if (!count) await store.copy(async () => { copied++ })
  }
  assert.equal(copied, 0)
})

test('explicit copying is single flight and announces success only after completion', async () => {
  const pending = deferred<void>()
  const store = new InterviewerStore({ interviewerQuestions: async (_id, language) => data(language ?? 'ru') }, '12')
  await store.load('en')
  const values: string[] = []
  const write = async (value: string) => { values.push(value); await pending.promise }
  const first = store.copy(write)
  await store.copy(write)
  assert.deepEqual(values, [numberedQuestions(data('en'))])
  assert.equal(store.getSnapshot().copying, true)
  assert.equal(store.getSnapshot().copied, false)
  pending.resolve()
  await first
  assert.equal(store.getSnapshot().copied, true)
  assert.equal(store.getSnapshot().copying, false)
  assert.equal(store.getSnapshot().manualText, null)
})

test('clipboard denial or missing API produces selectable plain text without automatic retry or raw details', async () => {
  const store = new InterviewerStore({ interviewerQuestions: async () => data() }, '12')
  await store.load('ru')
  let calls = 0
  await store.copy(async () => { calls++; throw new Error('fake-cookie fake-password https://private.invalid') })
  assert.equal(calls, 1)
  assert.equal(store.getSnapshot().copied, false)
  assert.equal(store.getSnapshot().manualText, numberedQuestions(data()))
  assert.doesNotMatch(JSON.stringify(store.getSnapshot()), /fake-cookie|fake-password|private.invalid/u)
  await store.copy(async () => { calls++ })
  assert.equal(calls, 2)
  assert.equal(store.getSnapshot().copied, true)
  assert.equal(store.getSnapshot().manualText, null)
})

test('late language reads are discarded and language changes clear the previous copy outcome', async () => {
  const english = deferred<InterviewerQuestions>()
  const store = new InterviewerStore({ interviewerQuestions: async (_id, language) => language === 'en' ? english.promise : data() }, '12')
  const old = store.load('en')
  await store.load('ru')
  english.resolve(data('en'))
  await old
  assert.equal(store.getSnapshot().data?.language, 'ru')
  await store.copy(async () => {})
  assert.equal(store.getSnapshot().copied, true)
  await store.load('en')
  assert.equal(store.getSnapshot().data?.language, 'en')
  assert.equal(store.getSnapshot().copied, false)
})

test('invalidated reads and pending copy outcomes never restore a previous screen', async () => {
  const pending = deferred<InterviewerQuestions>()
  const store = new InterviewerStore({ interviewerQuestions: () => pending.promise }, '12')
  const read = store.load('ru')
  store.invalidate()
  pending.resolve(data())
  await read
  assert.equal(store.getSnapshot().data, null)
  await store.load('ru')
  const clipboard = deferred<void>()
  const copy = store.copy(() => clipboard.promise)
  store.invalidate()
  clipboard.resolve()
  await copy
  assert.equal(store.getSnapshot().copied, false)
  assert.equal(store.getSnapshot().manualText, null)
  assert.equal(store.getSnapshot().data, null)
})

test('foreign topic/language results cannot be rendered or copied', async () => {
  for (const result of [{ ...data(), topic_id: '99' }, data('en')]) {
    const store = new InterviewerStore({ interviewerQuestions: async () => result }, '12')
    await store.load('ru')
    assert.equal(store.getSnapshot().kind, 'error')
    assert.equal(store.getSnapshot().data, null)
    let copied = false
    await store.copy(async () => { copied = true })
    assert.equal(copied, false)
  }
})

test('session loss and unpublish discard data; network error exposes no server detail', async () => {
  for (const [status, code, kind] of [[403, 'authentication_required', 'authentication'], [404, 'not_found', 'not_found'], [0, 'timeout', 'error']] as const) {
    const store = new InterviewerStore({ interviewerQuestions: async () => { throw new ApiError({ status, code, kind: status ? 'http' : 'network', message: 'fake-secret' }) } }, '12')
    await store.load('ru')
    assert.equal(store.getSnapshot().kind, kind)
    assert.equal(store.getSnapshot().data, null)
    assert.doesNotMatch(JSON.stringify(store.getSnapshot()), /fake-secret/u)
  }
})
