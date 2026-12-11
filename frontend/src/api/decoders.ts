import type {
  Account, Article, SectionsArticle, TopicSection, Attempt, ErrorEnvelope, ErrorFields, Language, PendingAttempt,
  Progress, PublicChoice, PublicQuestion, Result, SubmittedAttempt, Term, TopicSummary,
  PracticePreview, PendingPractice, SubmittedPractice, PracticeSubmission, PublicPracticeTask, PracticeNormalization, PracticeBlock,
  ActivityStatus, CompletionProgress, ResetProgress, TopicCompletion, SectionCompletion, SectionPractice,
  ReadingState, TopicReading, SectionArticle, SectionRead, SectionReadSummary, InterviewerQuestion, InterviewerQuestions,
} from './types.ts'

export type Decoder<T> = (value: unknown) => T

export class ContractError extends Error {
  constructor() {
    super('Unexpected API response.')
  }
}

function record(value: unknown): Record<string, unknown> {
  if (typeof value !== 'object' || value === null || Array.isArray(value)) throw new ContractError()
  return value as Record<string, unknown>
}

function object(value: unknown, required: string[], optional: string[] = []) {
  const item = record(value)
  if (required.some(key => !Object.hasOwn(item, key)) ||
      Object.keys(item).some(key => !required.includes(key) && !optional.includes(key))) throw new ContractError()
  return item
}

function sectionedMode(item: Record<string, unknown>): { assessment_mode?: 'sectioned' } {
  if (!Object.hasOwn(item, 'assessment_mode')) return {}
  if (item.assessment_mode !== 'sectioned') throw new ContractError()
  return { assessment_mode: 'sectioned' }
}
function scope(item: Record<string, unknown>): { section_id?: string; section_title?: string } {
  if (!Object.hasOwn(item, 'section_id') && !Object.hasOwn(item, 'section_title')) return {}
  if (!Object.hasOwn(item, 'section_id') || !Object.hasOwn(item, 'section_title')) throw new ContractError()
  return { section_id: sectionId(item.section_id), section_title: text(item.section_title) }
}

function text(value: unknown): string {
  if (typeof value !== 'string') throw new ContractError()
  return value
}

function id(value: unknown) {
  const result = text(value)
  if (!result) throw new ContractError()
  return result
}

function integer(value: unknown): number {
  if (typeof value !== 'number' || !Number.isSafeInteger(value) || value < 0) throw new ContractError()
  return value
}

function language(value: unknown): Language {
  if (value !== 'ru' && value !== 'en') throw new ContractError()
  return value
}

export function arrayOf<T>(decode: Decoder<T>): Decoder<T[]> {
  return value => {
    if (!Array.isArray(value)) throw new ContractError()
    return value.map(decode)
  }
}

export function dataOf<T>(value: unknown, decode: Decoder<T>): T {
  return decode(object(value, ['data']).data)
}

export function csrfToken(value: unknown): string {
  return id(object(value, ['csrf_token']).csrf_token)
}

export function account(value: unknown): Account {
  const item = object(value, ['user_id', 'email'])
  return { user_id: id(item.user_id), email: text(item.email) }
}

export function topicSummary(value: unknown): TopicSummary {
  const item = object(value, ['topic_id', 'title'])
  return { topic_id: id(item.topic_id), title: text(item.title) }
}

export function article(value: unknown): Article {
  const item = object(value, ['topic_id', 'title', 'language', 'article_body'])
  return {
    topic_id: id(item.topic_id), title: text(item.title),
    language: language(item.language), article_body: text(item.article_body),
  }
}

export function sectionsArticle(value: unknown): SectionsArticle {
  const item = object(value, ['topic_id', 'title', 'language', 'sections'])
  const positiveId = (value: unknown) => {
    const result = id(value)
    if (!/^[1-9][0-9]*$/u.test(result)) throw new ContractError()
    return result
  }
  const sections = arrayOf((value): TopicSection => {
    const section = object(value, ['section_id', 'position', 'title', 'article_body'])
    const position = integer(section.position)
    const title = text(section.title)
    const article_body = text(section.article_body)
    if (position < 1 || !title.trim() || !article_body.trim()) throw new ContractError()
    return { section_id: positiveId(section.section_id), position, title, article_body }
  })(item.sections)
  if (!sections.length || new Set(sections.map(section => section.section_id)).size !== sections.length ||
      sections.some((section, index) => index > 0 && section.position <= sections[index - 1].position)) throw new ContractError()
  const title = text(item.title)
  if (!title.trim()) throw new ContractError()
  return { topic_id: positiveId(item.topic_id), title, language: language(item.language), sections }
}

export function term(value: unknown): Term {
  const item = object(value, ['term_id', 'position', 'language', 'name', 'definition'])
  return {
    term_id: id(item.term_id), position: integer(item.position), language: language(item.language),
    name: text(item.name), definition: text(item.definition),
  }
}

export function interviewerQuestions(value: unknown): InterviewerQuestions {
  const item = object(value, ['topic_id', 'title', 'language', 'questions'])
  const questions = arrayOf((value): InterviewerQuestion => {
    const question = object(value, ['question_id', 'position', 'text'])
    const position = integer(question.position), body = text(question.text)
    if (!position || !body.trim()) throw new ContractError()
    return { question_id: sectionId(question.question_id), position, text: body }
  })(item.questions)
  const title = text(item.title)
  if (!title.trim() || new Set(questions.map(q => q.question_id)).size !== questions.length ||
      questions.some((q, index) => index > 0 && (q.position < questions[index - 1].position ||
        q.position === questions[index - 1].position && BigInt(q.question_id) <= BigInt(questions[index - 1].question_id)))) throw new ContractError()
  return { topic_id: sectionId(item.topic_id), title, language: language(item.language), questions }
}

function sectionId(value: unknown) {
  const result = id(value)
  if (!/^[1-9][0-9]*$/u.test(result) || BigInt(result) > 9223372036854775807n) throw new ContractError()
  return result
}
function readDate(value: unknown): string | null {
  if (value === null) return null
  const result = text(value)
  if (!result || !Number.isFinite(Date.parse(result))) throw new ContractError()
  return result
}
function readingState(value: unknown): ReadingState {
  const item = object(value, ['total_sections', 'read_sections', 'is_read', 'completion_contribution'])
  const total_sections = integer(item.total_sections), read_sections = integer(item.read_sections)
  if (!total_sections || read_sections > total_sections || item.is_read !== (read_sections === total_sections) ||
      typeof item.completion_contribution !== 'number' || !Number.isFinite(item.completion_contribution) ||
      item.completion_contribution < 0 || item.completion_contribution > 30) throw new ContractError()
  return { total_sections, read_sections, is_read: item.is_read as boolean, completion_contribution: item.completion_contribution }
}
function sectionSummary(value: unknown): SectionReadSummary {
  const item = object(value, ['section_id', 'position', 'title', 'read_at'])
  const position = integer(item.position), title = text(item.title)
  if (!position || !title.trim()) throw new ContractError()
  return { section_id: sectionId(item.section_id), position, title, read_at: readDate(item.read_at) }
}
export function topicReading(value: unknown): TopicReading {
  const item = object(value, ['topic_id', 'title', 'language', 'progress_generation', 'reading', 'sections'], ['assessment_mode'])
  const sections = arrayOf(sectionSummary)(item.sections), reading = readingState(item.reading)
  if (sections.length !== reading.total_sections || new Set(sections.map(row => row.section_id)).size !== sections.length ||
      sections.filter(row => row.read_at !== null).length !== reading.read_sections ||
      sections.some((row, index) => index > 0 && row.position <= sections[index - 1].position)) throw new ContractError()
  return { topic_id: sectionId(item.topic_id), title: text(item.title), language: language(item.language),
    progress_generation: progressGeneration(item.progress_generation), reading, sections, ...sectionedMode(item) }
}
export function sectionArticle(value: unknown): SectionArticle {
  const item = object(value, ['topic_id', 'topic_title', 'language', 'progress_generation', 'section', 'previous_section_id', 'next_section_id', 'reading'], ['assessment_mode'])
  const section = object(item.section, ['section_id', 'position', 'title', 'article_body', 'read_at'])
  const { article_body, ...summary } = section
  const body = text(article_body)
  if (!body.trim()) throw new ContractError()
  return { topic_id: sectionId(item.topic_id), topic_title: text(item.topic_title), language: language(item.language),
    progress_generation: progressGeneration(item.progress_generation), section: { ...sectionSummary(summary), article_body: body },
    previous_section_id: item.previous_section_id === null ? null : sectionId(item.previous_section_id),
    next_section_id: item.next_section_id === null ? null : sectionId(item.next_section_id), reading: readingState(item.reading), ...sectionedMode(item) }
}
export function sectionRead(value: unknown): SectionRead {
  const item = object(value, ['topic_id', 'section_id', 'read_at', 'progress_generation', 'reading'])
  const read_at = readDate(item.read_at)
  if (read_at === null) throw new ContractError()
  return { topic_id: sectionId(item.topic_id), section_id: sectionId(item.section_id), read_at,
    progress_generation: progressGeneration(item.progress_generation), reading: readingState(item.reading) }
}

function choice(value: unknown): PublicChoice {
  const item = object(value, ['choice_id', 'position', 'text'])
  return { choice_id: id(item.choice_id), position: integer(item.position), text: text(item.text) }
}

function question(value: unknown): PublicQuestion {
  const item = object(value, ['question_id', 'position', 'question_type', 'text', 'choices'])
  if (item.question_type !== 'single_choice' && item.question_type !== 'multiple_choice') throw new ContractError()
  return {
    question_id: id(item.question_id), position: integer(item.position), question_type: item.question_type,
    text: text(item.text), choices: arrayOf(choice)(item.choices),
  }
}

export function pendingAttempt(value: unknown): PendingAttempt {
  const item = object(value, ['attempt_id', 'topic_id', 'status', 'language', 'questions'], ['section_id', 'section_title'])
  if (item.status !== 'in_progress') throw new ContractError()
  return {
    attempt_id: id(item.attempt_id), topic_id: id(item.topic_id), status: item.status,
    language: language(item.language), questions: arrayOf(question)(item.questions), ...scope(item),
  }
}

function result(value: unknown): Result {
  const item = object(value, ['correct_count', 'total_count', 'percentage'])
  const correct_count = integer(item.correct_count)
  const total_count = integer(item.total_count)
  const percentage = item.percentage
  if (total_count === 0 || correct_count > total_count || typeof percentage !== 'number' ||
      !Number.isFinite(percentage) || percentage < 0 || percentage > 100) throw new ContractError()
  return { correct_count, total_count, percentage }
}

export function submittedAttempt(value: unknown): SubmittedAttempt {
  const item = object(value, [
    'attempt_id', 'topic_id', 'topic_title', 'status', 'submitted_language', 'submitted_at', 'result',
  ], ['section_id', 'section_title'])
  if (item.status !== 'submitted') throw new ContractError()
  return {
    attempt_id: id(item.attempt_id), topic_id: id(item.topic_id), topic_title: text(item.topic_title),
    status: item.status, submitted_language: language(item.submitted_language),
    submitted_at: text(item.submitted_at), result: result(item.result), ...scope(item),
  }
}

export function attempt(value: unknown): Attempt {
  return record(value).status === 'in_progress' ? pendingAttempt(value) : submittedAttempt(value)
}

export function progress(value: unknown): Progress {
  const item = object(value, ['topic_id', 'article_read_at', 'best_result', 'mastered'])
  if (typeof item.mastered !== 'boolean') throw new ContractError()
  return {
    topic_id: id(item.topic_id),
    article_read_at: item.article_read_at === null ? null : text(item.article_read_at),
    best_result: item.best_result === null ? null : result(item.best_result), mastered: item.mastered,
  }
}

export function progressGeneration(value: unknown): string {
  const generation = text(value)
  if (!/^[1-9][0-9]{0,18}$/.test(generation) || BigInt(generation) > 9223372036854775807n) throw new ContractError()
  return generation
}

function activityStatus(value: unknown): ActivityStatus {
  if (value !== 'unattempted' && value !== 'failed' && value !== 'passed') throw new ContractError()
  return value
}

function completionPercentage(value: unknown): number {
  if (typeof value !== 'number' || !Number.isFinite(value) || value < 0 || value > 100) throw new ContractError()
  return value
}

function topicCompletion(value: unknown): TopicCompletion {
  const item = object(value, ['topic_id', 'article_read_at', 'test', 'practice', 'completion_progress', 'mastered'], ['assessment_mode', 'sections'])
  const mode = sectionedMode(item)
  if (Boolean(mode.assessment_mode) !== Object.hasOwn(item, 'sections')) throw new ContractError()
  const test = object(item.test, ['status', 'best_result'])
  const status = activityStatus(test.status)
  const best = test.best_result === null ? null : result(test.best_result)
  if ((!mode.assessment_mode && (status === 'unattempted') !== (best === null)) || typeof item.mastered !== 'boolean') throw new ContractError()
  if (best && (status === 'passed') !== (BigInt(best.correct_count) * 100n >= BigInt(best.total_count) * 80n)) throw new ContractError()
  const practice = item.practice === null ? null : object(item.practice, ['task_id', 'status'])
  return {
    topic_id: id(item.topic_id), article_read_at: item.article_read_at === null ? null : text(item.article_read_at),
    test: { status, best_result: best },
    practice: practice === null ? null : { task_id: id(practice.task_id), status: activityStatus(practice.status) },
    completion_progress: completionPercentage(item.completion_progress), mastered: item.mastered,
    ...mode, ...(mode.assessment_mode ? { sections: arrayOf(sectionCompletion)(item.sections) } : {}),
  }
}

function sectionCompletion(value: unknown): SectionCompletion {
  const item = object(value, ['section_id', 'article_read_at', 'test', 'practice'])
  const test = object(item.test, ['status', 'best_result'])
  const status = activityStatus(test.status), best = test.best_result === null ? null : result(test.best_result)
  if ((status === 'unattempted') !== (best === null)) throw new ContractError()
  if (best && (status === 'passed') !== (BigInt(best.correct_count) * 100n >= BigInt(best.total_count) * 80n)) throw new ContractError()
  return { section_id: sectionId(item.section_id), article_read_at: readDate(item.article_read_at), test: { status, best_result: best },
    practice: arrayOf(value => { const task = object(value, ['task_id', 'status']); return { task_id: id(task.task_id), status: activityStatus(task.status) } })(item.practice) }
}

export function completionProgress(value: unknown): CompletionProgress {
  const item = object(value, ['progress_generation', 'overall_completion_progress', 'topics'])
  return { progress_generation: progressGeneration(item.progress_generation),
    overall_completion_progress: completionPercentage(item.overall_completion_progress), topics: arrayOf(topicCompletion)(item.topics) }
}

export function resetProgress(value: unknown): ResetProgress {
  return { progress_generation: progressGeneration(object(value, ['progress_generation']).progress_generation) }
}

function practiceMode(value: unknown): PracticeNormalization {
  if (value !== 'lf_trim_outer_v1' && value !== 'lf_exact_v1') throw new ContractError()
  return value
}
function practiceKind(value: unknown): 'single_correct_answer' {
  if (value !== 'single_correct_answer') throw new ContractError()
  return value
}
function practiceLimit(value: unknown): 5000 {
  if (value !== 5000) throw new ContractError()
  return value
}
export function practicePreview(value: unknown): PracticePreview {
  const item = object(value, ['topic_id', 'task_id', 'practice_kind', 'language', 'title', 'can_start', 'blocked_by', 'normalization_mode', 'answer_max_length'], ['section_id'])
  const blocked_by = arrayOf<PracticeBlock>(value => {
    if (value !== 'article_not_read' && value !== 'test_not_submitted') throw new ContractError()
    return value
  })(item.blocked_by)
  const ordered = ['article_not_read', 'test_not_submitted'].filter(code => blocked_by.includes(code as PracticeBlock))
  if (typeof item.can_start !== 'boolean' || item.can_start !== (blocked_by.length === 0) || ordered.join() !== blocked_by.join()) throw new ContractError()
  return { topic_id: id(item.topic_id), task_id: id(item.task_id), practice_kind: practiceKind(item.practice_kind),
    language: language(item.language), title: text(item.title), can_start: item.can_start, blocked_by,
    normalization_mode: practiceMode(item.normalization_mode), answer_max_length: practiceLimit(item.answer_max_length),
    ...(Object.hasOwn(item, 'section_id') ? { section_id: sectionId(item.section_id) } : {}) }
}

export function sectionPractice(value: unknown): SectionPractice {
  const item = object(value, ['topic_id', 'section_id', 'language', 'tasks'])
  const topic_id = id(item.topic_id), section_id = sectionId(item.section_id), locale = language(item.language)
  const tasks = arrayOf(value => {
    const row = object(value, ['topic_id', 'section_id', 'task_id', 'practice_kind', 'language', 'title', 'can_start', 'blocked_by', 'normalization_mode', 'answer_max_length', 'position', 'status', 'submission_id'])
    const { position, status, submission_id, ...preview } = row
    const task = practicePreview(preview)
    if (task.topic_id !== topic_id || task.section_id !== section_id || task.language !== locale) throw new ContractError()
    return { ...task, position: integer(position), status: activityStatus(status), submission_id: submission_id === null ? null : id(submission_id) }
  })(item.tasks)
  if (new Set(tasks.map(task => task.task_id)).size !== tasks.length || tasks.some((task, index) => !task.position || index > 0 && task.position <= tasks[index - 1].position)) throw new ContractError()
  return { topic_id, section_id, language: locale, tasks }
}
function publicPracticeTask(value: unknown): PublicPracticeTask {
  const item = object(value, ['practice_kind', 'source_type', 'title', 'prompt', 'source_text', 'input_data', 'environment', 'output_spec', 'normalization_mode', 'answer_max_length'])
  if (item.source_type !== 'python' && item.source_type !== 'sql' && item.source_type !== 'other') throw new ContractError()
  return { practice_kind: practiceKind(item.practice_kind), source_type: item.source_type,
    title: text(item.title), prompt: text(item.prompt), source_text: text(item.source_text), input_data: text(item.input_data),
    environment: text(item.environment), output_spec: text(item.output_spec), normalization_mode: practiceMode(item.normalization_mode), answer_max_length: practiceLimit(item.answer_max_length) }
}
export function pendingPractice(value: unknown): PendingPractice {
  const item = object(value, ['submission_id', 'topic_id', 'task_id', 'status', 'language', 'task'], ['section_id', 'section_title'])
  if (item.status !== 'in_progress') throw new ContractError()
  return { submission_id: id(item.submission_id), topic_id: id(item.topic_id), task_id: id(item.task_id), status: item.status,
    language: language(item.language), task: publicPracticeTask(item.task), ...scope(item) }
}
export function submittedPractice(value: unknown): SubmittedPractice {
  const item = object(value, ['submission_id', 'topic_id', 'task_id', 'task_title', 'status', 'submitted_language', 'submitted_at', 'result'], ['section_id', 'section_title'])
  if (item.status !== 'submitted') throw new ContractError()
  const result = object(item.result, ['verdict'])
  if (result.verdict !== 'correct' && result.verdict !== 'incorrect') throw new ContractError()
  return { submission_id: id(item.submission_id), topic_id: id(item.topic_id), task_id: id(item.task_id), task_title: text(item.task_title),
    status: item.status, submitted_language: language(item.submitted_language), submitted_at: text(item.submitted_at), result: { verdict: result.verdict }, ...scope(item) }
}
export function practiceSubmission(value: unknown): PracticeSubmission {
  return record(value).status === 'in_progress' ? pendingPractice(value) : submittedPractice(value)
}

export function errorEnvelope(value: unknown): ErrorEnvelope {
  const item = object(object(value, ['error']).error, ['code', 'message'], ['fields'])
  let fields: ErrorFields | undefined
  if (Object.hasOwn(item, 'fields')) {
    const inputs = ['email', 'password', 'language', 'answers', 'answer_text', 'question_id', 'choice_ids', 'topic_id', 'attempt_id', 'confirmation', 'request_id', 'non_field_errors']
    fields = Object.fromEntries(Object.entries(record(item.fields)).map(([key, messages]) => {
      if (!inputs.includes(key)) throw new ContractError()
      return [key, typeof messages === 'string' ? [messages] : arrayOf(text)(messages)]
    }))
  }
  return { error: { code: id(item.code), message: text(item.message), ...(fields === undefined ? {} : { fields }) } }
}
