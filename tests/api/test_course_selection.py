"""Bounded two-course import using synthetic packs on disposable PostgreSQL only."""

from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
import json

import pytest
from django.core.exceptions import ValidationError
from django.db import connection, connections

from apps.accounts.models import User
from apps.assessments.attempts import build_snapshot as assessment_snapshot
from apps.assessments.models import Attempt, TopicSectionProgress, UserProgressState
from apps.learning.models import Topic, TopicSection
from apps.practice.models import PracticeTask, PracticeSubmission
from apps.practice.services import build_snapshot as practice_snapshot
from tools import import_sectioned_course as importer
from .test_attempts import data
from .test_catalog import sign_in
from .test_session import TEST_PASSWORD


@pytest.fixture
def synthetic_python2(tmp_path):
    pack = deepcopy(importer.approved_pack())
    pack['code'] = 'PYTHON2'
    pack['titles'] = {'ru': 'Python 2 — синтетическая проверка', 'en': 'Python 2 — synthetic check'}
    source = tmp_path / 'python2.json'
    source.write_text(json.dumps(pack, ensure_ascii=False), encoding='utf-8')
    return source, pack


def load_second(source):
    return importer.import_course(connection.settings_dict['NAME'], confirmed=True, source=source, course='python2')


@pytest.mark.parametrize('course', ['python3', 'PYTHON2', '../python2', 'https://example.invalid/course.json', None, []])
def test_unknown_course_is_rejected_before_source_access(course):
    with pytest.raises(importer.CourseImportError, match='unsupported_course'):
        importer.course_source(course)


def test_default_course_and_explicit_pack_identity_remain_strict(synthetic_python2):
    source, pack = synthetic_python2
    assert importer.course_source() == importer.SOURCE
    assert importer.course_source('python2') == importer.ROOT / 'content/courses/python2/course.json'
    assert importer.approved_pack(source, course='python2') == pack
    with pytest.raises(importer.CourseImportError, match='source_not_approved'):
        importer.approved_pack(source)
    with pytest.raises(importer.CourseImportError, match='source_not_approved'):
        importer.approved_pack(importer.SOURCE, course='python2')


def test_cli_selects_only_fixed_allowlisted_sources(monkeypatch, synthetic_python2, capsys):
    source, _ = synthetic_python2
    original = importer.course_source
    monkeypatch.setattr(importer, 'course_source', lambda course='python1': source if course == 'python2' else original(course))
    assert importer.main(['--validate-only']) == 0
    assert capsys.readouterr().out == 'COURSE_IMPORT=VALID sections=3 questions=45 tasks=15\n'
    assert importer.main(['--course', 'python2', '--validate-only']) == 0
    assert 'COURSE_IMPORT=VALID' in capsys.readouterr().out
    for arguments in (['--course', '../python2'], ['--source', str(source)]):
        with pytest.raises(SystemExit) as error:
            importer.main(arguments)
        assert error.value.code == 2
        capsys.readouterr()


def test_second_course_and_noop_preserve_first_course_snapshots_read_and_generation(api_client, synthetic_python2):
    source, pack = synthetic_python2
    first = importer.import_course(connection.settings_dict['NAME'], confirmed=True)
    one = Topic.objects.get(pk=first.topic_id)
    section = one.sections.first()
    task = section.practice_tasks.first()
    owner = User.objects.create_user('two-course-owner@example.invalid', TEST_PASSWORD)
    TopicSectionProgress.objects.create(user=owner, section=section)
    attempt = Attempt.objects.create(user=owner, topic=one, section=section, content_snapshot=assessment_snapshot(one, section))
    submission = PracticeSubmission.objects.create(user=owner, task=task, task_snapshot=practice_snapshot(task, one))
    generation = UserProgressState.objects.create(user=owner, generation=4)
    before = (importer.stored_pack(one), Topic.objects.values().get(pk=one.pk),
              Attempt.objects.values().get(pk=attempt.pk), PracticeSubmission.objects.values().get(pk=submission.pk),
              list(TopicSectionProgress.objects.values()), UserProgressState.objects.values().get(pk=generation.pk))
    second = load_second(source)
    two = Topic.objects.get(pk=second.topic_id)
    assert second.created and two.curriculum_code == 'PYTHON2' and two.pk != one.pk
    assert set(first.section_ids).isdisjoint(second.section_ids)
    assert importer.stored_pack(two) == pack
    repeat_before = (two.revision, two.updated_at, list(two.sections.values_list('pk', flat=True)),
                     list(two.questions.values_list('pk', flat=True)), list(two.practice.tasks.values_list('pk', 'created_at', 'updated_at')))
    repeat = load_second(source)
    two.refresh_from_db()
    assert not repeat.created and repeat.topic_id == second.topic_id and repeat.section_ids == second.section_ids
    assert (two.revision, two.updated_at, list(two.sections.values_list('pk', flat=True)),
            list(two.questions.values_list('pk', flat=True)), list(two.practice.tasks.values_list('pk', 'created_at', 'updated_at'))) == repeat_before
    assert (importer.stored_pack(one), Topic.objects.values().get(pk=one.pk),
            Attempt.objects.values().get(pk=attempt.pk), PracticeSubmission.objects.values().get(pk=submission.pk),
            list(TopicSectionProgress.objects.values()), UserProgressState.objects.values().get(pk=generation.pk)) == before
    sign_in(api_client, owner)
    public_ids = {}
    for language in ('ru', 'en'):
        reading = data(api_client.get(f'/api/v1/topics/{two.pk}/reading/?language={language}'))
        public_ids[language] = [row['section_id'] for row in reading['sections']]
        assert public_ids[language] == [str(pk) for pk in second.section_ids]
        for row in reading['sections']:
            result = data(api_client.get(f"/api/v1/topics/{two.pk}/sections/{row['section_id']}/practice/?language={language}"))
            assert len(result['tasks']) == 5
            assert all(key not in str(result) for key in ('expected_answer', 'task_snapshot', 'correct_option_ids'))
    assert public_ids['ru'] == public_ids['en']
    changed = deepcopy(pack)
    changed['sections'][0]['questions'][0]['translations']['ru']['text'] += ' Changed synthetic source.'
    source.write_text(json.dumps(changed), encoding='utf-8')
    with pytest.raises(importer.CourseImportError, match='content_conflict'):
        load_second(source)
    two.refresh_from_db()
    assert importer.stored_pack(two) == pack and (two.revision, two.updated_at) == repeat_before[:2]


@pytest.mark.django_db
@pytest.mark.parametrize('course', ['python1', 'python2'])
def test_selected_course_keeps_explicit_local_database_confirmation(monkeypatch, synthetic_python2, course):
    source, _ = synthetic_python2
    options = {'course': course, 'source': source if course == 'python2' else None}
    name = connection.settings_dict['NAME']
    for database, confirmed in ((name, False), (name + '_wrong', True)):
        with pytest.raises(importer.CourseImportError, match='local_database_confirmation_required'):
            importer.import_course(database, confirmed=confirmed, **options)
    with monkeypatch.context() as patch:
        patch.setitem(connection.settings_dict, 'HOST', 'example.invalid')
        with pytest.raises(importer.CourseImportError, match='local_database_confirmation_required'):
            importer.import_course(name, confirmed=True, **options)
    assert not Topic.objects.exists()


@pytest.mark.django_db(transaction=True)
def test_python2_name_collision_and_publication_failure_never_change_python1(monkeypatch, synthetic_python2):
    source, pack = synthetic_python2
    first = importer.import_course(connection.settings_dict['NAME'], confirmed=True)
    one = Topic.objects.get(pk=first.topic_id)
    before = (importer.stored_pack(one), Topic.objects.values().get(pk=one.pk),
              Topic.objects.count(), TopicSection.objects.count(), PracticeTask.objects.count())
    collision = deepcopy(pack)
    collision['titles'] = deepcopy(importer.approved_pack()['titles'])
    source.write_text(json.dumps(collision), encoding='utf-8')
    with pytest.raises(importer.CourseImportError, match='content_conflict'):
        load_second(source)
    source.write_text(json.dumps(pack), encoding='utf-8')
    original = Topic.validate_for_publication
    def reject(topic):
        original(topic)
        if topic.curriculum_code == 'PYTHON2':
            raise ValidationError('Synthetic publication refusal')
    with monkeypatch.context() as patch:
        patch.setattr(Topic, 'validate_for_publication', reject)
        with pytest.raises(ValidationError):
            load_second(source)
    assert (importer.stored_pack(one), Topic.objects.values().get(pk=one.pk),
            Topic.objects.count(), TopicSection.objects.count(), PracticeTask.objects.count()) == before
    assert not Topic.objects.filter(curriculum_code='PYTHON2').exists()


@pytest.mark.django_db(transaction=True)
def test_concurrent_imports_lock_each_selected_course_independently(synthetic_python2):
    source, _ = synthetic_python2
    database = connection.settings_dict['NAME']
    def worker(course):
        connections.close_all()
        try:
            return course, importer.import_course(database, confirmed=True, course=course,
                source=source if course == 'python2' else None)
        finally:
            connections.close_all()
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(worker, ['python1', 'python2', 'python1', 'python2']))
    for course in ('python1', 'python2'):
        group = [result for selected, result in results if selected == course]
        assert sorted(result.created for result in group) == [False, True]
        assert len({result.topic_id for result in group}) == 1
    assert Topic.objects.count() == 2 and TopicSection.objects.count() == 6 and PracticeTask.objects.count() == 30
