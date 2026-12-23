"""Exercise consolidation on actual packs, through a real learner session."""
import httpx
import pytest
from django.contrib.sessions.models import Session
from django.db import connection

from apps.accounts.models import User
from apps.assessments.models import Attempt, TopicSectionProgress, UserProgressState
from apps.learning.models import Topic, TopicSection, Term
from apps.practice.models import PracticeSubmission, PracticeTask
from tools import python_core as core
from tools.python_core_release import read_manifest
from tools.import_sectioned_course import CourseImportError, import_course
from .test_attempts import data, post
from .test_catalog import sign_in
from .test_sectioned import paths, read
from .test_session import TEST_PASSWORD


def database():
    return connection.settings_dict["NAME"]


def pair():
    items = [import_course(database(), confirmed=True, course=name) for name in ("python1", "python2")]
    return tuple(Topic.objects.get(pk=item.topic_id) for item in items)


def merge(first, second):
    return core.consolidate(database(), confirmed=True,
                            expected=((first.pk, first.revision), (second.pk, second.revision)))


def state():
    return [list(model.objects.order_by("pk").values()) for model in (
        Topic, TopicSection, Term, PracticeTask, Attempt, PracticeSubmission, TopicSectionProgress,
        UserProgressState, Session, User,
    )]


def test_empty_database_and_repeat(api_client):
    action, pk, ids = core.consolidate(database(), confirmed=True, create=True)
    assert action == "created" and len(set(ids)) == 6
    topic = Topic.objects.get(status="published")
    assert topic.pk == pk and topic.curriculum_code == "PYTHON_CORE"
    expected = read_manifest()["release"]["sizes"]
    assert [s.questions.count() for s in topic.sections.all()] == expected["questions"]
    assert [s.practice_tasks.count() for s in topic.sections.all()] == expected["tasks"]
    assert topic.terms.count() == expected["terms"]
    before = state()
    assert core.consolidate(database(), confirmed=True, create=True) == ("unchanged", pk, ids)
    for name in ("python1", "python2"):
        with pytest.raises(CourseImportError, match="courses_consolidated"):
            import_course(database(), course=name, confirmed=True)
    assert state() == before


def test_reject_partial_stale_or_changed_sources_and_roll_back_final_failure(api_client, monkeypatch):
    first, second = pair()
    with pytest.raises(CourseImportError, match="unexpected_roots_or_revision"):
        core.consolidate(database(), confirmed=True, expected=((first.pk, first.revision), (second.pk, 999)))
    term = second.terms.first()
    term.position += 1
    term.save()
    with pytest.raises(CourseImportError, match="content_conflict"):
        merge(first, second)
    term.position -= 1
    term.save()
    before = state()
    original = core.verify_result

    def fail_after_publish(*args):
        original(*args)
        raise RuntimeError("final check failed")

    with monkeypatch.context() as patch:
        patch.setattr(core, "verify_result", fail_after_publish)
        with pytest.raises(RuntimeError, match="final check failed"):
            merge(first, second)
    assert state() == before
    assert merge(first, second)[0] == "merged"


def test_merge_preserves_sessions_answers_links_gates_and_progress(api_client):
    client = api_client
    first, second = pair()
    user = User.objects.create_user("core-owner@example.invalid", TEST_PASSWORD)
    sign_in(client, user)
    sections = [*first.sections.all(), *second.sections.all()]
    fourth = sections[3]
    task = fourth.practice_tasks.first()
    original_ids = [(section.pk, list(section.questions.values_list("pk", flat=True)),
                     list(section.practice_tasks.values_list("pk", flat=True))) for section in sections]
    old = paths(second, fourth)
    read(client, first, sections[0])
    read(client, second, fourth)
    pending = data(post(client, old + "/attempts/", {"language": "en"}), 201)
    attempt = Attempt.objects.get(pk=pending["attempt_id"])
    submit = {"language": "en", "answers": [
        {"question_id": row["question_id"], "choice_ids": [c["choice_id"] for c in row["choices"] if c["is_correct"]]}
        for row in attempt.content_snapshot["questions"]
    ]}
    url = f"/api/v1/attempts/{attempt.pk}/"
    result = data(post(client, url + "submit/", submit))
    assert result["result"]["correct_count"] == 15
    other = data(post(client, old + "/attempts/", {"language": "ru"}), 201)
    work_url = old + f"/practice/{task.pk}/submissions/"
    work = data(post(client, work_url, {"language": "ru"}), 201)
    trial = data(post(client, work_url, {"language": "en"}), 201)
    saved_url = f"/api/v1/practice-submissions/{work['submission_id']}/"
    trial_url = f"/api/v1/practice-submissions/{trial['submission_id']}/"
    data(post(client, saved_url + "submit/", {"language": "ru", "answer_text": task.expected_answer}))
    before = state()
    action, pk, ids = merge(first, second)
    assert action == "merged" and pk == first.pk and ids == tuple(s.pk for s in sections)
    after = state()
    assert after[4:] == before[4:]  # Including immutable Attempt.topic_id.
    assert [(s.pk, list(s.questions.values_list("pk", flat=True)[:15]),
             list(s.practice_tasks.values_list("pk", flat=True)[:5])) for s in first.sections.all()] == original_ids
    assert merge(first, second) == ("unchanged", pk, ids)
    assert state() == after
    assert [row["topic_id"] for row in data(client.get("/api/v1/topics/"))] == [str(pk)]
    for path in (f"/api/v1/topics/{second.pk}/reading/", old + "/", old + f"/practice/{task.pk}/"):
        response = client.get(path)
        assert response.status_code == 404 and response.headers["X-QIL-Canonical-Topic"] == str(pk)
    refused = post(client, old + "/attempts/", {"language": "en"})
    assert refused.status_code == 404 and "X-QIL-Canonical-Topic" not in refused.headers
    current = paths(first, fourth)
    assert data(client.get(current + "/practice/"))["tasks"][0]["can_start"]
    assert data(client.get(url))["result"] == result["result"]
    assert data(client.get(url))["topic_id"] == str(pk)
    assert data(client.get("/api/v1/attempts/"))[0]["topic_id"] == str(pk)
    assert [row["topic_id"] for row in data(client.get("/api/v1/progress/"))] == [str(pk)]
    assert data(post(client, url + "submit/", submit))["topic_title"].startswith("Python Core")
    assert data(client.get(saved_url))["topic_id"] == str(pk)
    assert data(client.get(trial_url))["topic_id"] == str(pk)
    progress = data(client.get("/api/v1/completion-progress/"))
    assert len(progress["topics"]) == 1 and not progress["topics"][0]["mastered"]
    components = 6 + sum(read_manifest()["release"]["sizes"]["tasks"])
    assert progress["overall_completion_progress"] == round(10 + 140 / components, 2)
    assert progress["topics"][0]["sections"][3]["practice"][0]["status"] == "passed"
    assert data(post(client, f"/api/v1/attempts/{other['attempt_id']}/submit/", submit))["result"] == result["result"]
    assert data(post(client, trial_url + "submit/", {"language": "en", "answer_text": task.expected_answer}))["result"]["verdict"] == "correct"
    with httpx.Client(base_url=client.base_url) as outsider:
        sign_in(outsider, User.objects.create_user("core-other@example.invalid", TEST_PASSWORD))
        for path in (url, saved_url):
            assert outsider.get(path).status_code == 404
        assert data(outsider.get("/api/v1/completion-progress/"))["overall_completion_progress"] == 0
