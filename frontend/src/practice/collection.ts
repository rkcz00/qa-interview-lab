import type { PracticePreview, PracticeSubmission } from '../api/types.ts'

// A task in the list is public preview metadata, never a server answer or snapshot.
export type PracticeTask = PracticePreview
export interface PracticeCollection {
  tasks: PracticeTask[]
  submissions: PracticeSubmission[]
}

// The current contracts return one resource. Cardinality is adapted here, not invented.
export function practiceCollection(preview: PracticePreview | null = null, submission: PracticeSubmission | null = null): PracticeCollection {
  return { tasks: preview === null ? [] : [preview], submissions: submission === null ? [] : [submission] }
}

export function canStartPracticeTask(tasks: readonly PracticeTask[], taskId: string, topicId: string): boolean {
  // A topic-wide start cannot safely choose between future multiple tasks.
  return tasks.length === 1 && tasks[0].task_id === taskId && tasks[0].topic_id === topicId && tasks[0].can_start
}

export function submissionForRoute(submissions: readonly PracticeSubmission[], id: string): PracticeSubmission | null {
  const matches = submissions.filter(item => item.submission_id === id)
  return matches.length === 1 ? matches[0] : null
}
