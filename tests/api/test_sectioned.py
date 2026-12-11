"""Section-scoped real TCP/HTTP, owner boundaries and immutable result lifecycle."""

from uuid import uuid4

import httpx
import pytest
from django.db import connection, transaction, IntegrityError
from django.core.exceptions import ValidationError

from apps.accounts.models import User
from apps.learning.models import Topic, TopicSection
from apps.learning.changes import edit_topics
from apps.learning.tests.sectioned_factory import create_sectioned_topic
from apps.assessments.models import Attempt, TopicSectionProgress
from apps.assessments.completion import completion_progress
from apps.practice.models import PracticeSubmission, PracticeTask
from .test_attempts import data, post, correct_answers
from .test_catalog import sign_in
from .test_registration import assert_error
from .test_session import TEST_PASSWORD


@pytest.fixture
def sectioned(api_client):
    topic = create_sectioned_topic()
    user = User.objects.create_user("section-owner@example.invalid", TEST_PASSWORD)
    sign_in(api_client, user)
    return api_client, user, topic, list(topic.sections.all())


def paths(topic, section):
    return f"/api/v1/topics/{topic.pk}/sections/{section.pk}"


def read(client, topic, section):
    return data(post(client, paths(topic, section) + "/read/", {}))


def finish(client, topic, section, language="ru"):
    pending = data(post(client, paths(topic, section) + "/attempts/", {"language": language}), 201)
    return pending, data(post(client, f"/api/v1/attempts/{pending['attempt_id']}/submit/", {"language": language, "answers": correct_answers(pending)}))


def test_read_first_section_unlocks_only_its_test_and_five_tasks(sectioned):
    client, user, topic, sections = sectioned
    base = paths(topic, sections[0])
    assert_error(post(client, base + "/attempts/", {"language": "ru"}), 403, "section_read_required")
    assert_error(post(client, f"/api/v1/topics/{topic.pk}/attempts/", {"language": "ru"}), 403, "section_assessment_required")
    assert_error(client.get(f"/api/v1/topics/{topic.pk}/practice/"), 403, "section_assessment_required")
    read(client, topic, sections[0])
    tasks = data(client.get(base + "/practice/"))["tasks"]
    assert len(tasks) == 5 and all(not task["can_start"] for task in tasks)
    first = tasks[0]["task_id"]
    assert_error(post(client, base + f"/practice/{first}/submissions/", {"language": "ru"}), 403, "practice_locked")
    pending, result = finish(client, topic, sections[0], "en")
    assert len(pending["questions"]) == 15 and pending["section_id"] == str(sections[0].pk)
    assert result["result"] == {"correct_count": 15, "total_count": 15, "percentage": 100.0}
    assert set(result["result"]) == {"correct_count", "total_count", "percentage"}
    tasks = data(client.get(base + "/practice/?language=en"))["tasks"]
    assert all(task["can_start"] for task in tasks)
    assert_error(post(client, paths(topic, sections[1]) + "/attempts/", {"language": "ru"}), 403, "section_read_required")
    submission = data(post(client, base + f"/practice/{first}/submissions/", {"language": "en"}), 201)
    answer_url = f"/api/v1/practice-submissions/{submission['submission_id']}/submit/"
    accepted = data(post(client, answer_url, {"language": "en", "answer_text": "2"}))
    assert accepted["result"] == {"verdict": "correct"}
    assert data(post(client, answer_url, {"language": "en", "answer_text": "2"})) == accepted
    assert_error(post(client, answer_url, {"language": "en", "answer_text": "different"}), 409, "practice_already_submitted")
    own = data(client.get(base + "/practice/"))["tasks"]
    assert own[0]["status"] == "passed" and own[0]["submission_id"] == submission["submission_id"]
    restarted = data(post(client, base + f"/practice/{first}/submissions/", {"language": "en"}), 201)
    assert restarted["submission_id"] != submission["submission_id"]
    assert data(client.get(f"/api/v1/practice-submissions/{submission['submission_id']}/")) == accepted
    serialized = str(pending) + str(result) + str(submission) + str(accepted) + str(own)
    assert all(key not in serialized for key in ("expected_answer", "snapshot", "is_correct", "submitted_answer"))
    assert_error(post(client, base + f"/practice/{sections[1].practice_tasks.first().pk}/submissions/", {"language": "ru"}), 404, "not_found")
    other_topic = create_sectioned_topic(sections=1)
    assert_error(post(client, paths(topic, other_topic.sections.get()) + "/attempts/", {"language": "ru"}), 404, "not_found")


def test_sectioned_completion_mastery_best_results_and_dynamic_publication(sectioned):
    client, user, topic, sections = sectioned
    read(client, topic, sections[0])
    finish(client, topic, sections[0])
    value = data(client.get('/api/v1/completion-progress/'))['topics'][0]
    assert value['completion_progress'] == 13.89  # 30/3 + 70/18; no other component passed.
    assert not value['mastered'] and value['sections'][0]['test']['status'] == 'passed'
    for section in sections[1:]:
        read(client, topic, section)
        finish(client, topic, section)
    value = data(client.get('/api/v1/completion-progress/'))['topics'][0]
    assert value['completion_progress'] == 41.67 and value['mastered']
    # Practice has separate results and never gates mastery.
    for section in sections:
        for task in data(client.get(paths(topic, section) + '/practice/'))['tasks']:
            pending = data(post(client, paths(topic, section) + f"/practice/{task['task_id']}/submissions/", {'language':'ru'}),201)
            expected = str(section.practice_tasks.get(pk=task['task_id']).expected_answer)
            data(post(client,f"/api/v1/practice-submissions/{pending['submission_id']}/submit/",{'language':'ru','answer_text':expected}))
    assert data(client.get('/api/v1/completion-progress/'))['overall_completion_progress'] == 100
    with edit_topics({topic.pk: Topic.objects.get(pk=topic.pk).revision}, using='default'):
        section = sections[-1]
        section.status='draft'
        section.save(expected_revision=Topic.objects.get(pk=topic.pk).revision)
    value = data(client.get('/api/v1/completion-progress/'))['topics'][0]
    assert value['completion_progress'] == 100 and len(value['sections']) == 2


def test_sectioned_ownership_csrf_reset_and_old_snapshots(sectioned):
    client, user, topic, sections = sectioned
    read(client, topic, sections[0])
    pending, result = finish(client,topic,sections[0])
    task = sections[0].practice_tasks.first()
    work = data(post(client,paths(topic,sections[0])+f'/practice/{task.pk}/submissions/',{'language':'ru'}),201)
    url=f"/api/v1/practice-submissions/{work['submission_id']}/"
    assert_error(client.post(url+'submit/',json={'language':'ru','answer_text':'2'}),403,'csrf_failed')
    other = User.objects.create_user('section-other@example.invalid',TEST_PASSWORD)
    with httpx.Client(base_url=client.base_url) as outsider:
        sign_in(outsider,other)
        assert_error(outsider.get(url),404,'not_found')
        assert_error(outsider.get(f"/api/v1/attempts/{pending['attempt_id']}/"),404,'not_found')
        assert data(outsider.get(paths(topic,sections[0])+'/practice/'))['tasks'][0]['submission_id'] is None
        assert data(outsider.get('/api/v1/completion-progress/'))['overall_completion_progress'] == 0
    snapshot=Attempt.objects.get(pk=pending['attempt_id']).content_snapshot
    topic.status='draft';topic.save()
    assert data(client.get(f"/api/v1/attempts/{pending['attempt_id']}/")) == result
    assert Attempt.objects.get(pk=pending['attempt_id']).content_snapshot == snapshot
    # An already started work still finishes by its immutable snapshot after unpublish.
    assert data(post(client,url+'submit/',{'language':'ru','answer_text':'2'}))['result']['verdict']=='correct'
    reset=data(post(client,'/api/v1/progress/reset/',{'confirmation':'reset_all_progress','request_id':str(uuid4())}))
    assert int(reset['progress_generation']) > 1
    assert not Attempt.objects.filter(user=user).exists() and not PracticeSubmission.objects.filter(user=user).exists()
    assert not TopicSectionProgress.objects.filter(user=user).exists()
    assert_error(client.get(url),404,'not_found')
    assert_error(client.get(f"/api/v1/attempts/{pending['attempt_id']}/"),404,'not_found')
    assert Topic.objects.filter(pk=topic.pk).exists()


def test_failed_section_test_unlocks_its_practice_and_exact_best_result_controls_progress(sectioned):
    client,user,topic,sections=sectioned
    section=sections[0];base=paths(topic,section)
    read(client,topic,section)
    for correct in (11,12,1):
        pending=data(post(client,base+'/attempts/',{'language':'ru'}),201)
        answers=correct_answers(pending)
        for index in range(correct,15):
            answers[index]['choice_ids']=[pending['questions'][index]['choices'][-1]['choice_id']]
        saved=data(post(client,f"/api/v1/attempts/{pending['attempt_id']}/submit/",{'language':'ru','answers':answers}))
        assert saved['result']['correct_count']==correct
        tasks=data(client.get(base+'/practice/'))['tasks']
        assert all(task['can_start'] for task in tasks)
        value=data(client.get('/api/v1/completion-progress/'))['topics'][0]['sections'][0]['test']
        assert value['status']==('failed' if correct==11 else 'passed')
        assert value['best_result']['correct_count']==(11 if correct==11 else 12)


def test_new_scoped_starts_reject_stale_generation_after_reset(sectioned):
    from .test_content_admin import csrf_header
    client,user,topic,sections=sectioned
    read(client,topic,sections[0]);finish(client,topic,sections[0])
    generation=data(client.get('/api/v1/completion-progress/'))['progress_generation']
    task=sections[0].practice_tasks.first()
    data(post(client,'/api/v1/progress/reset/',{'confirmation':'reset_all_progress','request_id':str(uuid4())}))
    headers={**csrf_header(client),'X-Progress-Generation':generation}
    for path in (paths(topic,sections[0])+'/attempts/',paths(topic,sections[0])+f'/practice/{task.pk}/submissions/'):
        assert_error(client.post(path,json={'language':'ru'},headers=headers),409,'progress_reset')
    assert not Attempt.objects.filter(user=user).exists() and not PracticeSubmission.objects.filter(user=user).exists()


def test_sectioned_without_practice_uses_only_its_published_tests(api_client):
    topic=create_sectioned_topic(tasks=0)
    user=User.objects.create_user('section-no-practice@example.invalid',TEST_PASSWORD);sign_in(api_client,user)
    section=topic.sections.first();read(api_client,topic,section);finish(api_client,topic,section)
    value=data(api_client.get('/api/v1/completion-progress/'))['topics'][0]
    assert value['completion_progress']==33.33 and not value['mastered']
    assert all(not row['practice'] for row in value['sections'])


def test_content_admin_can_edit_section_content_but_cannot_read_learner_models(sectioned):
    from .test_content_admin import content_editor,sign_in as admin_sign_in
    client,user,topic,sections=sectioned
    editor=content_editor('section-content-editor')
    with httpx.Client(base_url=client.base_url) as admin:
        admin_sign_in(admin,editor)
        question=sections[0].questions.first()
        response=admin.get(f'/admin/assessments/question/{question.pk}/change/')
        assert response.status_code==200 and 'name="section"' in response.text
        task=sections[0].practice_tasks.first()
        assert admin.get(f'/admin/practice/practicetask/{task.pk}/change/').status_code==200
        for path,expected in (('/admin/accounts/user/',403),('/admin/auth/group/',403),('/admin/assessments/attempt/',404),('/admin/assessments/topicsectionprogress/',404),('/admin/practice/practicesubmission/',404)):
            assert admin.get(path).status_code==expected
        assert not editor.has_perm('assessments.view_attempt') and not editor.has_perm('assessments.view_topicsectionprogress') and not editor.has_perm('practice.view_practicesubmission')


@pytest.mark.django_db
def test_sectioned_content_constraints_and_publication_are_atomic():
    topic=create_sectioned_topic()
    first,second,*_=topic.sections.all()
    task=first.practice_tasks.first()
    with pytest.raises(IntegrityError),transaction.atomic():
        from django.db.models import Model
        task.pk=None;task._state.adding=True
        Model.save(task)
    foreign=create_sectioned_topic(sections=1).sections.get()
    task=first.practice_tasks.first(); task.section=foreign
    with pytest.raises(ValidationError):task.full_clean()
    before=Topic.objects.get(pk=topic.pk).revision
    with pytest.raises(ValidationError):
        with edit_topics({topic.pk:before},using='default'):
            first.questions.all().delete()
    assert first.questions.count()==15 and Topic.objects.get(pk=topic.pk).revision==before
