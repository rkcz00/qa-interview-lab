import json
from pathlib import Path

import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError, connection, models, transaction

from apps.learning.changes import EditConflict, IncompleteContent, InvalidRevision, edit_topics
from apps.learning.models import InterviewerQuestion, InterviewerQuestionTranslation, Topic
from apps.learning.tests.test_content import bilingual_topic


EXAMPLES = json.loads((Path(__file__).resolve().parents[4] / 'tests/fixtures/interviewer_questions.json').read_text(encoding='utf-8'))['questions']


def seed_interviewer_questions(topic, count=3):
    """Explicit test-only content, within the ordinary atomic Topic operation."""
    topic.refresh_from_db()
    rows = []
    with edit_topics({topic.pk: topic.revision}, using='default'):
        for example in EXAMPLES[:count]:
            question = InterviewerQuestion(topic=topic, position=example['position'])
            models.Model.save(question)
            for language, text in example['translations'].items():
                models.Model.save(InterviewerQuestionTranslation(question=question, language=language, text=text))
            rows.append(question)
    topic.refresh_from_db()
    return rows


def test_optional_oral_questions_do_not_change_publication_or_activity_models(bilingual_topic):
    topic = bilingual_topic
    topic.status = 'published'
    topic.save()
    assert topic.interviewer_questions.count() == 0
    questions = seed_interviewer_questions(topic)
    assert topic.status == 'published'
    assert topic.questions.count() == 2  # Assessment remains its own model.
    assert not hasattr(questions[0], 'is_correct') and not hasattr(questions[0], 'expected_answer')
    assert list(topic.interviewer_questions.values_list('pk', flat=True)) == [questions[1].pk, questions[0].pk, questions[2].pk]


def test_incomplete_draft_pair_blocks_publication_and_preserves_old_data(bilingual_topic):
    topic = bilingual_topic
    question = InterviewerQuestion.objects.create(topic=topic, position=1, expected_revision=topic.revision)
    topic.refresh_from_db()
    InterviewerQuestionTranslation.objects.create(question=question, language='ru', text='Обсудите пример.', expected_revision=topic.revision)
    topic.refresh_from_db()
    revision = topic.revision
    topic.status = 'published'
    with pytest.raises(IncompleteContent) as rejected:
        topic.save()
    assert (rejected.value.status, rejected.value.error_code) == (400, 'incomplete_content')
    topic.refresh_from_db()
    assert topic.status == 'draft' and topic.revision == revision
    assert question.translations.get().text == 'Обсудите пример.'


@pytest.mark.parametrize('language', ['ru', 'en'])
@pytest.mark.parametrize('operation', ['blank', 'delete'])
def test_published_pair_cannot_be_broken_and_revision_rolls_back(bilingual_topic, language, operation):
    topic = bilingual_topic
    question = seed_interviewer_questions(topic, 1)[0]
    topic.status = 'published'
    topic.save()
    translation = question.translations.get(language=language)
    original, revision = translation.text, topic.revision
    with pytest.raises(IncompleteContent):
        if operation == 'delete':
            translation.delete(expected_revision=revision)
        else:
            translation.text = ' \t\n'
            translation.save(expected_revision=revision)
    topic.refresh_from_db()
    assert topic.revision == revision
    assert question.translations.get(language=language).text == original


def test_question_and_translation_writes_require_revision_and_keep_first_edit(bilingual_topic):
    topic = bilingual_topic
    question = seed_interviewer_questions(topic, 1)[0]
    translation = question.translations.get(language='en')
    revision = topic.revision
    translation.text = 'Please describe the situation in your own words.'
    translation.save(expected_revision=revision)
    with pytest.raises(EditConflict):
        question.position = 2
        question.save(expected_revision=revision)
    topic.refresh_from_db()
    assert topic.revision == revision + 1 and question.translations.get(language='en').text == translation.text
    assert InterviewerQuestion.objects.get(pk=question.pk).position == 20
    for obj in (question, translation):
        with pytest.raises(InvalidRevision):
            obj.save()
    for operation in (lambda: InterviewerQuestion.objects.update(position=5),
                      lambda: InterviewerQuestionTranslation.objects.all().delete(),
                      lambda: InterviewerQuestion.objects.bulk_create([InterviewerQuestion(topic=topic, position=1)])):
        with pytest.raises(ValidationError):
            operation()


def test_parent_changes_are_rejected_and_optional_question_can_be_removed(bilingual_topic):
    topic = bilingual_topic
    question, other_question = seed_interviewer_questions(topic, 2)
    translation = question.translations.get(language='en')
    other_topic = Topic.objects.create()
    question.topic = other_topic
    with pytest.raises(ValidationError) as rejected:
        question.save(expected_revision=other_topic.revision)
    assert rejected.value.code == 'immutable_parent'
    translation.question = other_question
    with pytest.raises(ValidationError) as rejected:
        translation.save(expected_revision=topic.revision)
    assert rejected.value.code == 'immutable_parent'
    topic.status = 'published'
    topic.save()
    for item in list(topic.interviewer_questions.all()):
        item.delete(expected_revision=topic.revision)
        topic.refresh_from_db()
    assert topic.status == 'published' and topic.interviewer_questions.count() == 0


def test_database_constraints_reject_bad_position_language_and_duplicate_pair(bilingual_topic):
    question = seed_interviewer_questions(bilingual_topic, 1)[0]
    for row, name in (
        (InterviewerQuestion(topic=bilingual_topic, position=0), 'learning_interviewer_position_positive'),
        (InterviewerQuestionTranslation(question=question, language='de', text='Text'), 'learning_interviewer_language_valid'),
        (InterviewerQuestionTranslation(question=question, language='ru', text='Повтор'), 'learning_interviewer_translation_unique'),
    ):
        with pytest.raises(IntegrityError) as rejected, transaction.atomic():
            models.Model.save(row)
            with connection.cursor() as cursor:
                cursor.execute('SET CONSTRAINTS ALL IMMEDIATE')
        assert rejected.value.__cause__.diag.constraint_name == name


@pytest.mark.django_db(transaction=True)
def test_additive_migration_keeps_existing_content_attempts_and_progress():
    import hashlib
    from django.db.migrations.executor import MigrationExecutor
    from django.utils import timezone

    assert connection.settings_dict['NAME'].startswith('test_qil006_')
    executor = MigrationExecutor(connection)
    latest = executor.loader.graph.leaf_nodes()
    previous = [node for node in latest if node[0] not in {'learning','assessments','practice'}] + [
        ('learning','0003_topic_sections'),('assessments','0005_topic_section_progress'),('practice','0001_initial')]
    executor.migrate(previous)
    try:
        old = MigrationExecutor(connection).loader.project_state(previous).apps
        topic = old.get_model('learning', 'Topic').objects.create(status='published', revision=19)
        section = old.get_model('learning', 'TopicSection').objects.create(topic_id=topic.pk, position=10, status='published')
        for language in ('ru', 'en'):
            old.get_model('learning', 'TopicTranslation').objects.create(topic_id=topic.pk, language=language, title=language + ' existing topic')
            old.get_model('learning', 'TopicSectionTranslation').objects.create(section_id=section.pk, language=language, title=language + ' section', article_body='Original body')
        user = old.get_model('accounts', 'User').objects.create(email='interviewer-migration@example.invalid', password='!')
        old.get_model('assessments', 'TopicProgress').objects.create(user_id=user.pk, topic_id=topic.pk, article_read_at=timezone.now())
        old.get_model('assessments', 'TopicSectionProgress').objects.create(user_id=user.pk, section_id=section.pk, read_at=timezone.now())
        old.get_model('assessments', 'Attempt').objects.create(user_id=user.pk, topic_id=topic.pk, content_snapshot={'historical': 'unchanged'})
        config = old.get_model('practice', 'TopicPractice').objects.create(topic_id=topic.pk)
        task = old.get_model('practice', 'PracticeTask').objects.create(topic_practice_id=config.pk)
        old.get_model('practice', 'PracticeSubmission').objects.create(user_id=user.pk, task_id=task.pk, task_snapshot={'historical': 'unchanged'})
        tracked = [('learning', 'Topic'), ('learning', 'TopicTranslation'), ('learning', 'TopicSection'), ('learning', 'TopicSectionTranslation'),
                   ('assessments', 'TopicProgress'), ('assessments', 'TopicSectionProgress'), ('assessments', 'Attempt'), ('practice', 'PracticeSubmission')]

        def fingerprints(apps):
            return {key: hashlib.sha256(json.dumps(list(apps.get_model(*key).objects.order_by('pk').values(
                        *[field.attname for field in old.get_model(*key)._meta.concrete_fields])), sort_keys=True, default=str).encode()).hexdigest()
                    for key in tracked}

        before = fingerprints(old)
        MigrationExecutor(connection).migrate(latest)
        new = MigrationExecutor(connection).loader.project_state(latest).apps
        assert fingerprints(new) == before
        assert new.get_model('learning','Topic').objects.get(pk=topic.pk).assessment_mode=='legacy_topic'
        assert new.get_model('assessments','Attempt').objects.get().section_id is None
        assert new.get_model('learning', 'InterviewerQuestion').objects.count() == 0
        assert new.get_model('learning', 'InterviewerQuestionTranslation').objects.count() == 0
    finally:
        MigrationExecutor(connection).migrate(latest)
