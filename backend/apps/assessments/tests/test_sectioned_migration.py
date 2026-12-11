"""The additive mode/nullable scopes never infer origins for existing learner work."""

import pytest
from django.db import connection
from django.db.migrations.executor import MigrationExecutor

from apps.accounts.models import User
from apps.assessments.models import Attempt, TopicProgress, UserProgressState
from apps.learning.models import Topic
from apps.learning.tests.test_content import create_bilingual_topic
from apps.practice.models import PracticeTask, PracticeSubmission
from apps.practice.services import build_snapshot
from apps.practice.tests.factories import create_practice
from tests.api.test_progress import store_historical_result


@pytest.mark.django_db(transaction=True)
def test_additive_sectioned_migrations_keep_legacy_ids_snapshots_dates_and_generation():
    topic=create_bilingual_topic()
    user=User.objects.create_user('sectioned-migration@example.invalid')
    task=create_practice(topic)
    mark=TopicProgress.objects.create(user=user,topic=topic)
    attempt=store_historical_result(user,topic,1,2)
    work=PracticeSubmission.objects.create(user=user,task=task,task_snapshot=build_snapshot(task,topic))
    state=UserProgressState.objects.create(user=user,generation=7)
    dates=(topic.created_at,topic.updated_at,task.created_at,task.updated_at,mark.article_read_at,attempt.created_at,attempt.submitted_at,work.created_at)
    executor=MigrationExecutor(connection)
    latest=executor.loader.graph.leaf_nodes()
    old=[('learning','0004_interviewer_questions'),('assessments','0005_topic_section_progress'),('practice','0001_initial')]
    try:
        executor.migrate(old)
        executor=MigrationExecutor(connection)
        before=executor.loader.project_state(old).apps
        assert before.get_model('assessments','Attempt').objects.get(pk=attempt.pk).content_snapshot==attempt.content_snapshot
        executor.migrate(latest)
        topic.refresh_from_db();task.refresh_from_db();mark.refresh_from_db();attempt.refresh_from_db();work.refresh_from_db();state.refresh_from_db()
        assert topic.assessment_mode=='legacy_topic' and topic.curriculum_code is None
        assert attempt.section_id is None and task.section_id is None
        assert (topic.created_at,topic.updated_at,task.created_at,task.updated_at,mark.article_read_at,attempt.created_at,attempt.submitted_at,work.created_at)==dates
        assert attempt.content_snapshot==before.get_model('assessments','Attempt').objects.get(pk=attempt.pk).content_snapshot
        assert work.task_snapshot==build_snapshot(task,topic) and state.generation==7
        assert Topic.objects.count()==1 and Attempt.objects.count()==1 and PracticeTask.objects.count()==1 and PracticeSubmission.objects.count()==1
    finally:
        executor=MigrationExecutor(connection)
        executor.migrate(latest)
