from concurrent.futures import ThreadPoolExecutor

import httpx
import pytest
from django.contrib.auth.models import Group
from django.db import transaction

from apps.accounts.models import User
from apps.assessments.models import Attempt, TopicProgress, TopicSectionProgress
from apps.learning.models import InterviewerQuestion, InterviewerQuestionTranslation, Topic
from apps.learning.tests.test_content import bilingual_topic
from apps.learning.tests.test_interviewer_questions import seed_interviewer_questions
from apps.practice.models import PracticeSubmission

from .pg_locks import wait_for_lock_waiters
from .test_catalog import learner_client, publish, assert_data
from .test_registration import assert_error
from .test_content_admin import editor, admin_url, post, RevisionFields, assert_error as assert_admin_error, csrf_header, content_editor, sign_in, TEST_PASSWORD


def url(topic):
    return f'/api/v1/topics/{getattr(topic, "pk", topic)}/interviewer-questions/'


def payload(topic, question=None, *, position=10, ru='Расскажите о простом примере.', en='Tell me about a simple example.'):
    data = {'position': position, '_save': 'Save', 'translations-TOTAL_FORMS': '2',
            'translations-INITIAL_FORMS': '2' if question else '0', 'translations-MIN_NUM_FORMS': '0', 'translations-MAX_NUM_FORMS': '2'}
    if question:
        data['expected_revision'] = topic.revision
    else:
        data['topic'] = f'{topic.pk}:{topic.revision}'
    for index, (language, text) in enumerate((('ru', ru), ('en', en))):
        data[f'translations-{index}-language'] = language
        data[f'translations-{index}-text'] = text
        if question:
            data[f'translations-{index}-id'] = question.translations.get(language=language).pk
    return data


def test_anonymous_content_is_not_exposed(api_client, bilingual_topic):
    assert_error(api_client.get(url(bilingual_topic)), 403, 'authentication_required')


@pytest.mark.parametrize('count', [0, 1, 3])
def test_public_read_exact_schema_languages_order_and_no_progress_mutations(learner_client, bilingual_topic, count):
    topic = bilingual_topic
    if count:
        seed_interviewer_questions(topic, count)
    publish(topic)
    for language in ('ru', 'en'):
        expected = {'topic_id': str(topic.pk), 'title': f'{language} title', 'language': language,
                    'questions': [{'question_id': str(q.pk), 'position': q.position, 'text': q.translations.get(language=language).text}
                                  for q in topic.interviewer_questions.all()]}
        assert_data(learner_client.get(url(topic), params={'language': language}), expected)
        if language == 'ru':
            assert_data(learner_client.get(url(topic)), expected)
    assert (TopicProgress.objects.count(), TopicSectionProgress.objects.count(), Attempt.objects.count(), PracticeSubmission.objects.count()) == (0, 0, 0, 0)
    assert not hasattr(topic, 'practice')


@pytest.mark.parametrize('query', ['?language=de', '?language=', '?language=ru&language=en', '?user_id=1', '?language=ru&extra=1'])
def test_invalid_query_is_exact_validation_error(learner_client, bilingual_topic, query):
    publish(bilingual_topic)
    assert_error(learner_client.get(url(bilingual_topic) + query), 400, 'validation_error')


def test_draft_missing_bad_id_and_unpublish_are_identical_not_found(learner_client, bilingual_topic):
    topic = bilingual_topic
    seed_interviewer_questions(topic)
    before = learner_client.get(url(topic)).json()
    assert_error(learner_client.get(url(topic)), 404, 'not_found')
    for identifier in ('999999999', '0', '01', '-1', 'invalid', '9223372036854775808'):
        denied = learner_client.get(url(identifier))
        assert_error(denied, 404, 'not_found')
        assert denied.json() == before
    publish(topic)
    assert learner_client.get(url(topic)).status_code == 200
    topic.status = 'draft'
    topic.save()
    assert learner_client.get(url(topic)).json() == before


def test_no_write_endpoint_and_owner_query_cannot_select_learner_data(learner_client, bilingual_topic):
    publish(bilingual_topic)
    denied = learner_client.post(url(bilingual_topic), json={}, headers=csrf_header(learner_client))
    assert_error(denied, 405, 'method_not_allowed')
    assert denied.headers['Allow'] == 'GET'
    assert_error(learner_client.get(url(bilingual_topic), params={'user_id': '1'}), 400, 'validation_error')


def test_editor_adds_complete_pair_atomically_to_published_topic_and_edits_order(editor, bilingual_topic):
    topic = bilingual_topic
    publish(topic)
    revision = topic.revision
    add = admin_url(InterviewerQuestion, 'add')
    assert f'{topic.pk}:{revision}' in RevisionFields(editor.get(add)).options
    response = post(editor, add, payload(topic))
    assert response.status_code == 302
    question = topic.interviewer_questions.get()
    topic.refresh_from_db()
    assert topic.revision == revision + 1 and question.translations.count() == 2
    revision = topic.revision
    response = post(editor, admin_url(InterviewerQuestion, 'change', question), payload(topic, question, position=30, en='Please explain your example.'))
    assert response.status_code == 302
    topic.refresh_from_db()
    question.refresh_from_db()
    assert topic.revision == revision + 1 and question.position == 30
    assert question.translations.get(language='en').text == 'Please explain your example.'


def test_editor_incomplete_pair_invalid_form_and_stale_changes_never_partially_save(editor, bilingual_topic):
    topic = bilingual_topic
    publish(topic)
    revision = topic.revision
    assert post(editor, admin_url(InterviewerQuestion, 'add'), payload(topic, position=0)).status_code == 200
    topic.refresh_from_db()
    assert topic.revision == revision and not topic.interviewer_questions.exists()
    assert_admin_error(post(editor, admin_url(InterviewerQuestion, 'add'), payload(topic, en=' \n')), 400, 'incomplete_content')
    topic.refresh_from_db()
    assert topic.revision == revision and not topic.interviewer_questions.exists()
    question = seed_interviewer_questions(topic, 1)[0]
    stale = payload(topic, question, position=50)
    translation = question.translations.get(language='en')
    original = translation.text
    assert_admin_error(post(editor, admin_url(InterviewerQuestion, 'change', question), payload(topic, question, en='')), 400, 'incomplete_content')
    topic.refresh_from_db()
    assert topic.revision == revision + 1 and question.translations.get(language='en').text == original
    assert post(editor, admin_url(InterviewerQuestion, 'change', question), payload(topic, question, position=40)).status_code == 302
    assert_admin_error(post(editor, admin_url(InterviewerQuestion, 'change', question), stale), 409, 'edit_conflict')
    question.refresh_from_db()
    assert question.position == 40


def test_content_admin_has_only_fifteen_content_models_and_plain_staff_is_denied(editor, api_client, bilingual_topic):
    group = Group.objects.get(name='Content Admin')
    models = set(group.permissions.values_list('content_type__app_label', 'content_type__model'))
    assert len(models) == 15
    for model in (InterviewerQuestion, InterviewerQuestionTranslation):
        assert (model._meta.app_label, model._meta.model_name) in models
        assert editor.get(admin_url(model, 'changelist')).status_code == 200
        assert editor.get(admin_url(model, 'add')).status_code == 200
    assert not models.intersection({('accounts', 'user'), ('auth', 'group'), ('assessments', 'attempt'),
                                   ('assessments', 'topicprogress'), ('assessments', 'topicsectionprogress'), ('practice', 'practicesubmission')})
    staff = User.objects.create_user('interviewer-plain-staff@example.invalid', TEST_PASSWORD, is_staff=True)
    with httpx.Client(base_url=api_client.base_url, trust_env=False) as plain:
        sign_in(plain, staff)
        for model in (InterviewerQuestion, InterviewerQuestionTranslation):
            assert plain.get(admin_url(model, 'add')).status_code == 403


def test_concurrent_editor_requests_keep_first_payload_and_one_revision(editor, bilingual_topic):
    topic = bilingual_topic
    question = seed_interviewer_questions(topic, 1)[0]
    publish(topic)
    before = topic.revision
    data = payload(topic, question, position=50, en='First committed oral question.')
    target = admin_url(InterviewerQuestion, 'change', question)
    with httpx.Client(base_url=editor.base_url, trust_env=False, timeout=20) as second:
        sign_in(second, content_editor('second-interviewer-editor'))
        with ThreadPoolExecutor(max_workers=2) as pool:
            with transaction.atomic():
                Topic.objects.select_for_update().get(pk=topic.pk)
                first = pool.submit(post, editor, target, data)
                wait_for_lock_waiters('learning_topic', 1)
                later = pool.submit(post, second, target, {**data, 'position': 60, 'translations-1-text': 'Rejected later oral question.'})
                wait_for_lock_waiters('learning_topic', 2)
            responses = [first.result(), later.result()]
    assert responses[0].status_code == 302
    assert_admin_error(responses[1], 409, 'edit_conflict')
    question.refresh_from_db()
    topic.refresh_from_db()
    assert topic.revision == before + 1
    assert question.position == 50
    assert question.translations.get(language='en').text == 'First committed oral question.'
