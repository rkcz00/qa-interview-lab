"""Real HTTP/TCP reads of the imported editorial set; no learner state writes."""

import hashlib
import json

from django.apps import apps
from django.db import connection

from tools import import_interviewer_questions as importer
from apps.accounts.models import User
from apps.assessments.models import Attempt, TopicProgress, TopicSectionProgress, UserProgressState
from apps.learning.tests.test_interviewer_import import import_topic
from apps.practice.models import PracticeSubmission
from apps.practice.tests.factories import create_practice

from .test_catalog import learner_client, assert_data
from .test_progress import store_historical_result
from .test_section_progress import assert_public
from .test_interviewer_questions import url
from .test_practice import start_url, pending
from .test_attempts import post


def progress_counts():
    return tuple(model.objects.count() for model in
        (TopicProgress, TopicSectionProgress, Attempt, PracticeSubmission, UserProgressState))


def preserved_state():
    # Compare complete synthetic content/private rows without printing their values.
    return {model._meta.label: hashlib.sha256(json.dumps(
        list(model.objects.order_by('pk').values()), sort_keys=True, default=str).encode()).hexdigest()
        for model in apps.get_models() if model._meta.app_label in {'accounts', 'learning', 'assessments', 'practice'}
        and model._meta.model_name not in {'topic', 'interviewerquestion', 'interviewerquestiontranslation'}}


def test_imported_ru_en_order_common_ids_and_progress_remain_exact(learner_client, import_topic):
    topic = import_topic
    user = User.objects.get(email='catalog-learner@example.invalid')
    create_practice(topic)
    TopicSectionProgress.objects.create(user=user, section=topic.sections.get())
    store_historical_result(user, topic, 4, 5)
    pending(post(learner_client, start_url(topic), {'language': 'en'}), status=201, language='en')
    before_counts = progress_counts()
    progress_response = learner_client.get('/api/v1/completion-progress/')
    reading_response = learner_client.get(f'/api/v1/topics/{topic.pk}/reading/')
    assert progress_response.status_code == reading_response.status_code == 200
    before_progress, before_reading = progress_response.json(), reading_response.json()
    before_content = preserved_state()
    result = importer.import_interviewer_questions(connection.settings_dict['NAME'],
        confirmed=True, expected_revision=topic.revision)
    assert result.created and result.question_count == 8
    source = importer.approved_data()
    ids = None
    for language in ('ru', 'en'):
        rows = list(topic.interviewer_questions.all())
        expected = {'topic_id': str(topic.pk), 'title': source['topic']['title'][language], 'language': language,
            'questions': [{'question_id': str(row.pk), 'position': item['position'], 'text': item['translations'][language]}
                          for row, item in zip(rows, source['questions'], strict=True)]}
        response = learner_client.get(url(topic), params={'language': language})
        assert_data(response, expected)
        assert_public(response.json())
        current_ids = [item['question_id'] for item in response.json()['data']['questions']]
        if ids is not None:
            assert current_ids == ids
        ids = current_ids
    assert learner_client.get('/api/v1/completion-progress/').json() == before_progress
    assert learner_client.get(f'/api/v1/topics/{topic.pk}/reading/').json() == before_reading
    assert progress_counts() == before_counts
    assert preserved_state() == before_content
    repeated = importer.import_interviewer_questions(connection.settings_dict['NAME'],
        confirmed=True, expected_revision=topic.revision)
    assert not repeated.created and repeated.revision == result.revision
    assert progress_counts() == before_counts
    assert preserved_state() == before_content
