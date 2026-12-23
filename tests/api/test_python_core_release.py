"""Version transition on PostgreSQL, including work begun before the change."""
from copy import deepcopy
import json
import re

import pytest
from django.contrib.sessions.models import Session

from apps.accounts.models import User
from apps.assessments.models import Attempt, TopicProgress, TopicSectionProgress, UserProgressState
from apps.learning.models import Topic
from apps.practice.models import PracticeSubmission
from tools import python_core as core
from tools import python_core_release as release
from tools.import_sectioned_course import CourseImportError, stored_pack
from .test_attempts import data, post
from .test_catalog import sign_in
from .test_python_core import database, state
from .test_sectioned import paths, read
from .test_session import TEST_PASSWORD


def sample(base):
    files = {}
    sections = []
    for name, row in zip(release.ARTICLES, base["sections"], strict=True):
        ru, en = (row["translations"][lang] for lang in ("ru", "en"))
        def article(item):
            return re.sub(r"^(#+ .+) \{#([a-z0-9-]+)\}$", r'<a id="\2"></a>\n\1',
                          item["article_body"], flags=re.M)
        files[name] = (f"# {ru['title']} / {en['title']}\n## Русский\n{article(ru)}\n\nПроверка.\n"
                       f"## English\n{article(en)}\n\nCheck.\n## Источники\nTest").encode()
        sections.append({"code": row["code"], "questions": [], "tasks": []})
    for key, position in (("questions", 160), ("tasks", 60)):
        item = deepcopy(base["sections"][0][key][0])
        item["position"] = position
        sections[0][key].append(item)
    return files, {"schema": "qil-python-core-additions-v1", "sections": sections,
                   "terms": [{**base["terms"][0], "position": 170}]}


def synthetic(base):
    files, additions = sample(base)
    return release.project(base, {**files, "ADDITIONS.json": json.dumps(additions).encode()})


def test_release_schema_anchors_and_original_positions():
    base = core.source_packs()[2]
    assert release.sizes(synthetic(base)) == {
        "questions": [16, 15, 15, 15, 15, 15], "tasks": [6, 5, 5, 5, 5, 5], "terms": 17,
    }
    for change in ("position", "key", "anchor", "translation", "evidence", "normalization"):
        files, additions = sample(base)
        first = additions["sections"][0]
        if change == "position":
            first["questions"][0]["position"] = 150
        elif change == "key":
            for choice in first["questions"][0]["choices"]:
                choice["is_correct"] = False
        elif change == "anchor":
            files["S01.md"] = files["S01.md"].replace(b'ru-condition"', b'ru-renamed"')
        elif change == "translation":
            del additions["terms"][0]["translations"]["en"]
        elif change == "evidence":
            first["tasks"][0]["evidence"] = {}
        else:
            first["tasks"][0]["expected_answer"] = "output\r\n"
        with pytest.raises(CourseImportError):
            release.project(base, {**files, "ADDITIONS.json": json.dumps(additions).encode()})


def test_reviewed_release_is_pinned_and_evidence_covers_every_addition(monkeypatch):
    base = core.source_packs()[2]
    pin = release.read_manifest()["release"]
    files = release.checked_files(pin)
    target = release.current_pack(base)
    for old, new in zip(base["sections"], target["sections"], strict=True):
        assert old["questions"] == new["questions"][:15]
        assert old["tasks"] == new["tasks"][:5]
        assert all(old["translations"][lang]["article_body"] != new["translations"][lang]["article_body"]
                   for lang in ("ru", "en"))
    assert base["terms"] == target["terms"][:16]
    with pytest.raises(CourseImportError, match="ready_hash_mismatch"):
        release.checked_files({**pin, "ready_sha256": "0"*64})
    evidence = json.loads(files["ASSESSMENT_EVIDENCE.json"])
    evidence["items"][0]["evidence"]["en"] = ["S01.md#ru-running"]
    files["ASSESSMENT_EVIDENCE.json"] = json.dumps(evidence).encode()
    with pytest.raises(CourseImportError, match="invalid_evidence_anchor"):
        release.check_evidence(target, files)
    manifest = release.read_manifest()
    manifest["release"]["sizes"]["terms"] += 1
    monkeypatch.setattr(release, "read_manifest", lambda: manifest)
    with pytest.raises(CourseImportError, match="core_release_mismatch"):
        release.current_pack(base)


def create_base(monkeypatch):
    with monkeypatch.context() as patch:
        patch.setattr(core, "current_pack", lambda base: base)
        _, pk, _ = core.consolidate(database(), confirmed=True, create=True)
    return Topic.objects.get(pk=pk)


def upgrade(key):
    return core.consolidate(database(), confirmed=True, upgrade=key)


def test_upgrade_guards_rollback_and_repeat(transactional_db, monkeypatch):
    topic = create_base(monkeypatch)
    monkeypatch.setattr(core, "current_pack", synthetic)
    key = core.inspect_base(database())
    before = state()
    old = stored_pack(topic)
    for wrong in [(key[0]+1, *key[1:]), (key[0], key[1]+1, key[2]), (*key[:2], "0"*64)]:
        with pytest.raises(CourseImportError, match="unexpected_upgrade_baseline"):
            upgrade(wrong)
    term = topic.terms.first().translations.first()
    original = term.definition
    term.definition = "Unexpected local edit"
    term.save()
    with pytest.raises(CourseImportError, match="content_conflict"):
        upgrade(key)
    term.definition = original
    term.save()
    apply = core.apply_release
    def fail(*args):
        apply(*args)
        assert args[0].questions.count() == 91
        raise RuntimeError("fail after publication")
    with monkeypatch.context() as patch:
        patch.setattr(core, "apply_release", fail)
        with pytest.raises(RuntimeError, match="fail after publication"):
            upgrade(key)
    assert state() == before and stored_pack(topic) == old
    assert upgrade(key)[0] == "upgraded"
    after = state()
    assert upgrade(key)[0] == "unchanged"
    assert state() == after and stored_pack(topic) == synthetic(old)


def learner_rows():
    return [list(model.objects.order_by("pk").values()) for model in (
        Attempt, PracticeSubmission, User, Session, UserProgressState, TopicProgress, TopicSectionProgress,
    )]


def test_upgrade_preserves_pending_and_graded_work(api_client, monkeypatch):
    client = api_client
    topic = create_base(monkeypatch)
    section = topic.sections.first()
    user = User.objects.create_user("core-update@example.invalid", TEST_PASSWORD)
    sign_in(client, user)
    read(client, topic, section)
    base = paths(topic, section)
    def start():
        return data(post(client, base + "/attempts/", {"language": "en"}), 201)
    completed, pending = start(), start()
    snapshot = Attempt.objects.get(pk=pending["attempt_id"]).content_snapshot
    answers = {"language": "en", "answers": [
        {"question_id": row["question_id"], "choice_ids": [c["choice_id"] for c in row["choices"] if c["is_correct"]]}
        for row in snapshot["questions"]
    ]}
    def submit(item):
        return data(post(client, f"/api/v1/attempts/{item['attempt_id']}/submit/", answers))
    result = submit(completed)
    task = section.practice_tasks.first()
    def work():
        item = data(post(client, base + f"/practice/{task.pk}/submissions/", {"language": "ru"}), 201)
        return f"/api/v1/practice-submissions/{item['submission_id']}/submit/"
    graded, unfinished = work(), work()
    payload = {"language": "ru", "answer_text": task.expected_answer}
    data(post(client, graded, payload))
    before = learner_rows()
    upgrade(core.inspect_base(database()))
    assert learner_rows() == before
    assert data(client.get("/api/v1/completion-progress/"))["overall_completion_progress"] == 8.41
    assert submit(completed) == result
    assert submit(pending)["result"] == {"correct_count": 15, "total_count": 15, "percentage": 100}
    assert data(post(client, unfinished, payload))["result"]["verdict"] == "correct"
    fresh = start()
    assert len(fresh["questions"]) == 18
    assert not any(key in str(fresh) for key in ("snapshot", "is_correct", "expected_answer"))
