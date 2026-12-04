"""Approved import is explicit, exact, single-flight and all-or-nothing on PostgreSQL."""

from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
import json
import os
from pathlib import Path
import subprocess
import sys

import pytest
from django.core.exceptions import ValidationError
from django.db import OperationalError, connection, connections, transaction
from django.db.migrations.executor import MigrationExecutor

sys.path.insert(0, str(Path(__file__).resolve().parents[4]))
from tools import import_interviewer_questions as importer
from tools import load_demo_content
from apps.learning.changes import EditConflict, IncompleteContent, InvalidRevision, edit_topics
from apps.learning.models import InterviewerQuestion, InterviewerQuestionTranslation, Topic, TopicTranslation
from tests.api.pg_locks import wait_for_lock_waiters


@pytest.fixture
def import_topic(db):
    topic = load_demo_content.create_demo_content(connection.settings_dict['NAME'], confirmed=True)
    topic.status = 'published'
    topic.save()
    return topic


def run_import(topic, **kwargs):
    return importer.import_interviewer_questions(connection.settings_dict['NAME'],
        confirmed=kwargs.pop('confirmed', True), expected_revision=kwargs.pop('expected_revision', topic.revision), **kwargs)


def source_file(tmp_path, data):
    path = tmp_path / 'approved.json'
    path.write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')
    return path


def test_approved_source_has_exact_eight_bilingual_questions_and_preserves_text():
    data = importer.approved_data()
    assert data['source_status'] == 'editorially_approved'
    assert [q['position'] for q in data['questions']] == list(range(10, 81, 10))
    assert len(data['questions']) == 8
    assert all(set(q['translations']) == {'ru', 'en'} for q in data['questions'])
    before = deepcopy(data)
    assert importer.validate_data(data) == before


@pytest.mark.parametrize(('path', 'value'), [
    (('source_status',), 'draft'), (('source_status',), None), (('topic',), []),
    (('topic', 'title'), {'ru': 'Title'}), (('topic', 'title', 'en'), ' '),
    (('questions',), []), (('questions',), {}), (('questions', 0), None),
    (('questions', 0, 'position'), True), (('questions', 0, 'position'), 0),
    (('questions', 0, 'position'), -1), (('questions', 0, 'position'), '10'),
    (('questions', 0, 'position'), 10.5), (('questions', 0, 'position'), 2**31),
    (('questions', 1, 'position'), 10), (('questions', 1, 'position'), 5),
    (('questions', 0, 'translations'), {'ru': 'Text'}),
    (('questions', 0, 'translations'), {'ru': 'Text', 'en': 'Text', 'de': 'Text'}),
    (('questions', 0, 'translations', 'ru'), ''), (('questions', 0, 'translations', 'en'), '\t\n'),
    (('questions', 0, 'translations', 'en'), None), (('questions', 0, 'translations', 'en'), 1),
    (('questions', 0, 'translations', 'en'), 'bad\0text'),
    (('questions', 0, 'translations', 'en'), '\ud800'),
])
def test_invalid_approved_structure_is_rejected(path, value):
    data = deepcopy(importer.approved_data())
    node = data
    for key in path[:-1]:
        node = node[key]
    node[path[-1]] = value
    with pytest.raises(importer.InterviewerImportError):
        importer.validate_data(data)


@pytest.mark.parametrize('content', [b'not-json', b'\xff', b'{"source_status":1,"source_status":2}', b' ' * 1_000_001],
                         ids=['invalid-json', 'invalid-utf8', 'duplicate-keys', 'oversize'])
def test_invalid_file_and_duplicate_keys_are_rejected_without_values(tmp_path, content):
    path = tmp_path / 'invalid.json'
    path.write_bytes(content)
    with pytest.raises(importer.InterviewerImportError) as rejected:
        importer.approved_data(path)
    assert str(rejected.value) in {'invalid_source_file', 'duplicate_json_key'}


def test_unknown_fields_are_rejected():
    data = deepcopy(importer.approved_data())
    data['questions'][0]['expected_answer'] = 'not-oral-content'
    with pytest.raises(importer.InterviewerImportError, match='invalid_source_schema'):
        importer.validate_data(data)


def test_first_import_and_identical_repeat_keep_ids_and_one_revision(import_topic):
    topic = import_topic
    before_titles = list(TopicTranslation.objects.values_list('pk', 'title', 'article_body'))
    first = run_import(topic)
    first_updated_at = Topic.objects.get(pk=topic.pk).updated_at
    ids = list(topic.interviewer_questions.values_list('pk', flat=True))
    assert first.created and first.question_count == 8 and first.revision == topic.revision + 1
    assert InterviewerQuestionTranslation.objects.count() == 16
    for _ in range(2):
        repeated = run_import(topic)  # Original revision remains safe for this read-only no-op.
        assert not repeated.created and repeated.revision == first.revision
        assert list(topic.interviewer_questions.values_list('pk', flat=True)) == ids
    assert list(TopicTranslation.objects.values_list('pk', 'title', 'article_body')) == before_titles
    assert topic.questions.count() == 2 and topic.terms.count() == 3 and topic.sections.count() == 1
    topic.refresh_from_db()
    assert topic.revision == first.revision and topic.status == 'published'
    assert topic.updated_at == first_updated_at


@pytest.mark.parametrize('kind', ['partial', 'different', 'extra'])
def test_existing_partial_different_or_extra_set_refuses_changes(import_topic, tmp_path, kind):
    data = deepcopy(importer.approved_data())
    if kind == 'partial':
        data['questions'] = data['questions'][:4]
    elif kind == 'different':
        data['questions'][0]['translations']['en'] = 'A different discussion question.'
    else:
        data['questions'].append({'position': 90, 'translations': {'ru': 'Другой вопрос.', 'en': 'Another question.'}})
    run_import(import_topic, source=source_file(tmp_path, data))
    before = list(InterviewerQuestionTranslation.objects.values_list('pk', 'question_id', 'language', 'text'))
    import_topic.refresh_from_db()
    revision, updated = import_topic.revision, import_topic.updated_at
    with pytest.raises(importer.InterviewerImportError, match='questions_conflict'):
        run_import(import_topic)
    import_topic.refresh_from_db()
    assert (import_topic.revision, import_topic.updated_at) == (revision, updated)
    assert list(InterviewerQuestionTranslation.objects.values_list('pk', 'question_id', 'language', 'text')) == before


@pytest.mark.parametrize('kind', ['duplicate', 'partial_title', 'draft'])
def test_ambiguous_mismatched_or_draft_topic_refuses_changes(import_topic, kind):
    titles = importer.approved_data()['topic']['title']
    if kind == 'duplicate':
        other = Topic.objects.create()
        for language, title in titles.items():
            TopicTranslation.objects.create(topic=other, language=language, title=title)
    elif kind == 'partial_title':
        with edit_topics({import_topic.pk: import_topic.revision}, using='default'):
            translation = import_topic.translations.get(language='en')
            translation.title = 'Another title'
            translation.save()
        import_topic.refresh_from_db()
    else:
        import_topic.status = 'draft'
        import_topic.save()
    revision = Topic.objects.get(pk=import_topic.pk).revision
    with pytest.raises(importer.InterviewerImportError):
        run_import(import_topic)
    assert not InterviewerQuestion.objects.exists()
    assert Topic.objects.get(pk=import_topic.pk).revision == revision


def test_missing_topic_is_not_created(db):
    with pytest.raises(importer.InterviewerImportError, match='topic_not_unique'):
        importer.import_interviewer_questions(connection.settings_dict['NAME'], confirmed=True, expected_revision=1)
    assert not Topic.objects.exists()


@pytest.mark.parametrize('revision', [None, True, 0, -1, 2**63])
def test_invalid_revision_is_rejected(import_topic, revision):
    with pytest.raises(InvalidRevision):
        run_import(import_topic, expected_revision=revision)
    assert not InterviewerQuestion.objects.exists()


def test_confirmation_database_identity_and_stale_revision_are_enforced(import_topic):
    with pytest.raises(importer.InterviewerImportError, match='database_confirmation_required'):
        run_import(import_topic, confirmed=False)
    with pytest.raises(importer.InterviewerImportError, match='database_confirmation_required'):
        importer.import_interviewer_questions('not-the-active-database', confirmed=True, expected_revision=import_topic.revision)
    with pytest.raises(EditConflict):
        run_import(import_topic, expected_revision=import_topic.revision - 1)
    assert not InterviewerQuestion.objects.exists()


def test_final_publication_failure_rolls_back_all_rows_revision_and_date(import_topic, monkeypatch):
    original = InterviewerQuestion.validate_for_publication
    def reject_last(question):
        original(question)
        if question.position == 80:
            raise ValidationError('Synthetic publication refusal', code='synthetic_refusal')
    monkeypatch.setattr(InterviewerQuestion, 'validate_for_publication', reject_last)
    revision, updated = import_topic.revision, import_topic.updated_at
    with pytest.raises(IncompleteContent):
        run_import(import_topic)
    import_topic.refresh_from_db()
    assert not InterviewerQuestion.objects.exists() and not InterviewerQuestionTranslation.objects.exists()
    assert (import_topic.revision, import_topic.updated_at) == (revision, updated)


def _thread_import(database, revision):
    connections.close_all()
    try:
        return importer.import_interviewer_questions(database, confirmed=True, expected_revision=revision)
    finally:
        connections.close_all()


@pytest.mark.django_db(transaction=True)
def test_concurrent_same_import_creates_one_set_under_topic_lock(import_topic):
    database, revision = connection.settings_dict['NAME'], import_topic.revision
    with ThreadPoolExecutor(max_workers=2) as pool:
        with transaction.atomic():
            Topic.objects.select_for_update().get(pk=import_topic.pk)
            futures = [pool.submit(_thread_import, database, revision) for _ in range(2)]
            wait_for_lock_waiters('learning_topic', 2)
        results = [future.result(timeout=20) for future in futures]
    assert sorted(result.created for result in results) == [False, True]
    assert InterviewerQuestion.objects.count() == 8 and InterviewerQuestionTranslation.objects.count() == 16
    assert Topic.objects.get(pk=import_topic.pk).revision == revision + 1


@pytest.mark.django_db(transaction=True)
def test_explicit_cli_first_repeat_and_safe_conflict(import_topic):
    database = connection.settings_dict['NAME']
    env = dict(os.environ, POSTGRES_DB=database, POSTGRES_TEST_DB='unused_import_cli', PYTHONDONTWRITEBYTECODE='1')
    command = [sys.executable, '-B', str(importer.ROOT / 'tools/import_interviewer_questions.py'),
        '--database', database, '--expected-revision', str(import_topic.revision), '--confirm-import']
    for state in ('created', 'unchanged'):
        run = subprocess.run(command, cwd=importer.ROOT, env=env, capture_output=True, timeout=30)
        assert run.returncode == 0 and not run.stderr
        assert f'INTERVIEWER_IMPORT=PASS state={state}'.encode() in run.stdout
    import_topic.refresh_from_db()
    translation = import_topic.interviewer_questions.first().translations.get(language='en')
    edited = 'Editor changed this question; fake-password cookie=https://invalid.example/private'
    translation.text = edited
    translation.save(expected_revision=import_topic.revision)
    run = subprocess.run(command, cwd=importer.ROOT, env=env, capture_output=True, timeout=30)
    assert run.returncode == 1 and not run.stderr
    assert run.stdout.splitlines() == [b'INTERVIEWER_IMPORT=FAIL code=questions_conflict; no partial import saved']
    assert InterviewerQuestion.objects.count() == 8
    translation.refresh_from_db()
    assert translation.text == edited


@pytest.mark.django_db(transaction=True)
@pytest.mark.parametrize('commit_accepted', [True, False], ids=['commit-accepted-ack-lost', 'commit-rejected'])
def test_cli_unverified_commit_requires_inspection_before_retry(import_topic, monkeypatch, capsys, commit_accepted):
    database = connection.settings_dict['NAME']
    revision, updated_at = import_topic.revision, import_topic.updated_at
    command = ['--database', database, '--expected-revision', str(revision), '--confirm-import']
    wrapper = connections['default']
    original_commit = wrapper.commit
    commit_calls = 0

    def lose_commit_confirmation():
        nonlocal commit_calls
        commit_calls += 1
        if commit_accepted:
            original_commit()  # PostgreSQL has committed; only its acknowledgement is lost.
        raise OperationalError('synthetic private database diagnostic')

    monkeypatch.setattr(wrapper, 'commit', lose_commit_confirmation)
    try:
        exit_code = importer.main(command)
    finally:
        monkeypatch.setattr(wrapper, 'commit', original_commit)
        connections.close_all()

    output = capsys.readouterr()
    assert commit_calls == 1 and exit_code == 1
    assert output.out.splitlines() == [
        'INTERVIEWER_IMPORT=FAIL code=import_outcome_unverified; inspect current database state before retry'
    ]
    assert output.err == '' and 'synthetic private database diagnostic' not in output.out

    persisted_ids = list(InterviewerQuestion.objects.order_by('position').values_list('pk', flat=True))
    persisted_revision = Topic.objects.get(pk=import_topic.pk).revision
    if commit_accepted:
        assert len(persisted_ids) == 8 and InterviewerQuestionTranslation.objects.count() == 16
        assert persisted_revision == revision + 1
    else:
        assert persisted_ids == [] and InterviewerQuestionTranslation.objects.count() == 0
        assert persisted_revision == revision
        assert Topic.objects.get(pk=import_topic.pk).updated_at == updated_at

    assert importer.main(command) == 0
    retry = capsys.readouterr()
    assert f'state={"unchanged" if commit_accepted else "created"}' in retry.out
    assert InterviewerQuestion.objects.count() == 8 and InterviewerQuestionTranslation.objects.count() == 16
    if commit_accepted:
        assert list(InterviewerQuestion.objects.order_by('position').values_list('pk', flat=True)) == persisted_ids
        assert Topic.objects.get(pk=import_topic.pk).revision == persisted_revision


@pytest.mark.django_db(transaction=True)
def test_cli_unexpected_error_after_commit_does_not_claim_rollback(import_topic, monkeypatch, capsys):
    original_import = importer.import_interviewer_questions

    def imported_then_lost_result(*args, **kwargs):
        original_import(*args, **kwargs)
        raise RuntimeError('synthetic private diagnostic')

    monkeypatch.setattr(importer, 'import_interviewer_questions', imported_then_lost_result)
    command = ['--database', connection.settings_dict['NAME'], '--expected-revision', str(import_topic.revision), '--confirm-import']
    assert importer.main(command) == 1
    output = capsys.readouterr()
    assert output.out.splitlines() == [
        'INTERVIEWER_IMPORT=FAIL code=import_outcome_unverified; inspect current database state before retry'
    ]
    assert output.err == '' and 'synthetic private diagnostic' not in output.out
    assert InterviewerQuestion.objects.count() == 8 and InterviewerQuestionTranslation.objects.count() == 16


@pytest.mark.django_db(transaction=True)
def test_cli_known_stale_revision_keeps_business_refusal_code(import_topic, capsys):
    command = ['--database', connection.settings_dict['NAME'],
        '--expected-revision', str(import_topic.revision - 1), '--confirm-import']
    assert importer.main(command) == 1
    output = capsys.readouterr()
    assert output.out.splitlines() == ['INTERVIEWER_IMPORT=FAIL code=edit_conflict; no partial import saved']
    assert output.err == ''
    assert not InterviewerQuestion.objects.exists() and not InterviewerQuestionTranslation.objects.exists()


@pytest.mark.django_db(transaction=True)
def test_cli_cannot_replace_the_authoritative_editorial_source(import_topic, tmp_path):
    data = deepcopy(importer.approved_data())
    data['questions'][0]['translations']['en'] = 'Unapproved replacement with an approval marker.'
    replacement = source_file(tmp_path, data)
    database = connection.settings_dict['NAME']
    env = dict(os.environ, POSTGRES_DB=database, POSTGRES_TEST_DB='unused_import_cli', PYTHONDONTWRITEBYTECODE='1')
    command = [sys.executable, '-B', str(importer.ROOT / 'tools/import_interviewer_questions.py'),
        '--database', database, '--expected-revision', str(import_topic.revision), '--confirm-import', '--source', str(replacement)]
    run = subprocess.run(command, cwd=importer.ROOT, env=env, capture_output=True, timeout=30)
    assert run.returncode == 2 and not run.stdout
    assert b'unrecognized arguments: --source' in run.stderr
    assert not InterviewerQuestion.objects.exists() and not InterviewerQuestionTranslation.objects.exists()
    assert Topic.objects.get(pk=import_topic.pk).revision == import_topic.revision


@pytest.mark.django_db(transaction=True)
def test_pending_section_progress_migration_is_refused_without_running_guard():
    assert connection.settings_dict['NAME'].startswith('test_qil006_')
    executor = MigrationExecutor(connection)
    latest = executor.loader.graph.leaf_nodes()
    try:
        executor.migrate([('assessments', '0004_user_progress_state')])
        with pytest.raises(importer.InterviewerImportError, match='migrations_pending'):
            importer.import_interviewer_questions(connection.settings_dict['NAME'], confirmed=True, expected_revision=1)
        assert ('assessments', '0005_topic_section_progress') not in MigrationExecutor(connection).loader.applied_migrations
        assert not Topic.objects.exists()
    finally:
        MigrationExecutor(connection).migrate(latest)
