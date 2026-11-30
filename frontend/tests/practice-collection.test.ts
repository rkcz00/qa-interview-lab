import assert from 'node:assert/strict'
import test from 'node:test'
import type { PracticePreview, SubmittedPractice } from '../src/api/types.ts'
import { canStartPracticeTask, practiceCollection, submissionForRoute } from '../src/practice/collection.ts'

const task: PracticePreview = { topic_id: '1', task_id: '2', practice_kind: 'single_correct_answer', language: 'ru', title: 'Вывод Python',
  can_start: true, blocked_by: [], normalization_mode: 'lf_trim_outer_v1', answer_max_length: 5000 }
const submission: SubmittedPractice = { submission_id: '3', topic_id: '1', task_id: '2', task_title: 'Вывод Python', status: 'submitted',
  submitted_language: 'en', submitted_at: '2026-11-30T10:00:00Z', result: { verdict: 'correct' } }

test('single-resource transport becomes empty or one-element collections without fabricated tasks', () => {
  assert.deepEqual(practiceCollection(), { tasks: [], submissions: [] })
  const collection = practiceCollection(task, submission)
  assert.deepEqual(collection, { tasks: [task], submissions: [submission] })
  assert.equal(collection.tasks[0], task)
  assert.equal(collection.submissions[0], submission)
  collection.tasks.pop()
  assert.deepEqual(practiceCollection(task).tasks, [task])
})

test('topic-wide start is enabled only for the single available task in that topic', () => {
  assert.equal(canStartPracticeTask([task], '2', '1'), true)
  assert.equal(canStartPracticeTask([], '2', '1'), false)
  assert.equal(canStartPracticeTask([task], '99', '1'), false)
  assert.equal(canStartPracticeTask([task], '2', '99'), false)
  assert.equal(canStartPracticeTask([{ ...task, can_start: false }], '2', '1'), false)
  assert.equal(canStartPracticeTask([task, { ...task, task_id: '4' }], '2', '1'), false)
})

test('detail rendering selects the exact submission route and rejects missing or ambiguous IDs', () => {
  const another = { ...submission, submission_id: '4' }
  assert.equal(submissionForRoute([another, submission], '3'), submission)
  assert.equal(submissionForRoute([], '3'), null)
  assert.equal(submissionForRoute([submission], '99'), null)
  assert.equal(submissionForRoute([submission, submission], '3'), null)
  assert.deepEqual(submission.result, { verdict: 'correct' })
})
