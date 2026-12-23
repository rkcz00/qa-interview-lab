"""Explicit, atomic Python Core consolidation. Never run on startup or by migrate."""
import argparse
import hashlib
import ipaddress
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "backend")]

from tools.import_sectioned_course import (
    CourseImportError, append_activities, append_terms, approved_pack, check_target, course_source,
    import_course, stored_pack,
)
from tools.prepare_python1_pack import build_pack
from tools.python_core_release import current_pack, digest, read_manifest, sizes


def require(condition, code="content_conflict"):
    if not condition:
        raise CourseImportError(code)


def source_packs():
    manifest = read_manifest()
    require(manifest["schema"] == "qil-python-core-v1" and set(manifest["titles"]) == {"ru", "en"})
    require([row["course"] for row in manifest["sources"]] == ["python1", "python2"])
    originals = []
    sections, terms = [], []
    for row in manifest["sources"]:
        name = row["course"]
        raw = course_source(name).read_bytes()
        require(hashlib.sha256(raw).hexdigest() == row["sha256"], "source_hash_mismatch")
        pack = approved_pack(course=name)
        require(pack == build_pack(name) == json.loads(raw), "source_projection_mismatch")
        originals.append(pack)
        for section in pack["sections"]:
            index = len(sections) + 1
            sections.append({**section, "position": 10 * index, "code": f"P{index}"})
        for term in pack["terms"]:
            terms.append({**term, "position": 10 * (len(terms) + 1)})
    require(len(terms) == 16 and len(sections) == 6)
    base = {**originals[0], "code": "PYTHON_CORE", "titles": manifest["titles"],
            "sections": sections, "terms": terms}
    require(digest(base) == manifest["base_sha256"], "core_base_mismatch")
    return *originals, base


def validate_history(roots):
    from django.db.models import Q
    from apps.assessments.models import Attempt
    from apps.practice.models import PracticeSubmission
    ids = [topic.pk for topic in roots]
    attempts = Attempt.objects.filter(Q(topic_id__in=ids) | Q(section__topic_id__in=ids))
    for attempt in attempts.select_related("section").iterator():
        require(attempt.section_id and attempt.section.topic_id == attempt.topic_id
                and attempt.content_snapshot.get("section_id") == str(attempt.section_id)
                and attempt.content_snapshot.get("topic_id") == str(attempt.topic_id), "attempt_scope_conflict")
    works = PracticeSubmission.objects.filter(task__topic_practice__topic_id__in=ids)
    for work in works.select_related("task__topic_practice").iterator():
        require(work.task_snapshot.get("topic_id") == str(work.task.topic_practice.topic_id)
                and work.task_snapshot.get("section_id") == str(work.task.section_id)
                and work.task_snapshot.get("task_id") == str(work.task_id), "practice_scope_conflict")


def move_children(first, second, pack):
    """The sole parent change, inside both locked roots. No learner payloads are written."""
    from django.db import connection
    from django.db.models import F
    from apps.assessments.models import Question
    from apps.learning.models import Term

    with connection.cursor() as cursor:
        for topic, code in ((first, "PYTHON_CORE"), (second, "PYTHON2_MERGED")):
            cursor.execute("UPDATE learning_topic SET curriculum_code=%s WHERE id=%s AND curriculum_code=%s",
                           (code, topic.pk, topic.curriculum_code))
            require(cursor.rowcount == 1)
            topic.curriculum_code = code
        second.status = "draft"
        for language, title in pack["titles"].items():
            require(first.translations.filter(language=language).update(title=title) == 1)
        ids = list(second.sections.values_list("pk", flat=True))
        cursor.execute("UPDATE learning_topicsection SET topic_id=%s, position=position+30 WHERE topic_id=%s",
                       (first.pk, second.pk))
        require(cursor.rowcount == 3)
        cursor.execute("UPDATE practice_practicetask SET topic_practice_id=%s "
                       "WHERE topic_practice_id=%s AND section_id=ANY(%s)",
                       (first.practice.pk, second.practice.pk, ids))
        require(cursor.rowcount == 15)
    require(Term.objects.filter(topic=second).update(topic=first, position=F("position") + 10) == 15)
    require(Question.objects.filter(topic=second, section_id__in=ids).update(topic=first) == 45)


def verify_result(first, second, pack, original_second):
    require(first.status == "published" and second.status == "draft")
    require(first.assessment_mode == second.assessment_mode == "sectioned")
    require(first.curriculum_code == "PYTHON_CORE" and second.curriculum_code == "PYTHON2_MERGED")
    require(stored_pack(first) == pack)
    require({t.language: t.title for t in second.translations.all()} == original_second["titles"])
    require(not any(rows.exists() for rows in (
        second.sections, second.terms, second.questions, second.practice.tasks,
        second.interviewer_questions, second.attempts.exclude(section__topic=first),
    )))
    require(second.practice.practice_kind == "single_correct_answer")
    return first.pk, tuple(first.sections.values_list("pk", flat=True))


def baseline_key(first, second, base, target, revision):
    """Bind the operator decision to the TCP cluster, both roots and original content IDs."""
    from django.db import connection
    from apps.assessments.models import Choice
    with connection.cursor() as cursor:
        cursor.execute("SELECT current_database(), oid, host(inet_server_addr()), inet_server_port(), "
                       "(SELECT system_identifier FROM pg_control_system()) FROM pg_database "
                       "WHERE datname=current_database()")
        endpoint = cursor.fetchone()
    client = connection.connection.info
    require(ipaddress.ip_address(client.hostaddr).is_loopback and endpoint[2], "local_tcp_required")
    return digest({
        "endpoint": [client.hostaddr, client.port, *endpoint],
        "roots": [first.pk, revision, first.practice.pk, second.pk, second.revision],
        "base": digest(base), "target": digest(target),
        "sections": list(first.sections.values_list("pk", "position")),
        "terms": list(first.terms.filter(position__lte=160).values_list("pk", "position")),
        "questions": list(first.questions.filter(position__lte=150).values_list("pk", "section_id", "position")),
        "choices": list(Choice.objects.filter(question__topic=first, question__position__lte=150)
                        .values_list("pk", "question_id", "position")),
        "tasks": list(first.practice.tasks.filter(position__lte=50).values_list("pk", "section_id", "position")),
    })


def inspect_base(database):
    from django.db import connection, transaction
    from apps.learning.models import Topic
    check_target(database, True)
    _, two, base = source_packs()
    target = current_pack(base)
    with transaction.atomic():
        with connection.cursor() as cursor:
            cursor.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
        first = Topic.objects.get(curriculum_code="PYTHON_CORE")
        second = Topic.objects.get(curriculum_code="PYTHON2_MERGED")
        verify_result(first, second, base, two)
        return first.pk, first.revision, baseline_key(first, second, base, target, first.revision)


def apply_release(topic, base, target):
    from django.db import connection, models
    from apps.learning.changes import edit_topics
    with edit_topics({topic.pk: topic.revision}, using=connection.alias):
        append_terms(topic, target["terms"][len(base["terms"]):])
        for section, old, updated in zip(topic.sections.all(), base["sections"], target["sections"], strict=True):
            for translation in section.translations.all():
                body = updated["translations"][translation.language]["article_body"]
                if translation.article_body != body:
                    translation.article_body = body
                    # The enclosing root transaction validates the whole tree and advances revision once.
                    models.Model.save(translation, update_fields=["article_body"])
            append_activities(topic, topic.practice, section,
                              updated["questions"][len(old["questions"]):],
                              updated["tasks"][len(old["tasks"]):])
    topic.refresh_from_db()


def consolidate(database, *, confirmed=False, create=False, expected=None, upgrade=None):
    """expected is ((python1_id, revision), (python2_id, revision)) for an existing pair."""
    from django.db import connection, transaction
    from django.db.models import Q
    from apps.learning.changes import edit_topics
    from apps.learning.models import Topic

    check_target(database, confirmed)
    one, two, core = source_packs()
    target = current_pack(core)
    if upgrade is not None:
        require(not create and expected is None and target != core, "invalid_upgrade")
    titles = [title for pack in (one, two, core) for title in pack["titles"].values()]
    codes = ("PYTHON1", "PYTHON2", "PYTHON_CORE", "PYTHON2_MERGED")
    with transaction.atomic():
        with connection.cursor() as cursor:
            cursor.execute("SET LOCAL lock_timeout='5s'")
            for code in codes:
                cursor.execute("SELECT pg_advisory_xact_lock(hashtext(%s))", ("qil-course:" + code,))
            # Also serialize direct child writes, including practice starts and pending submits.
            cursor.execute("LOCK TABLE learning_topic, learning_topictranslation, learning_topicsection, "
                           "learning_topicsectiontranslation, learning_term, learning_termtranslation, "
                           "learning_interviewerquestion, assessments_question, assessments_questiontranslation, "
                           "assessments_choice, assessments_choicetranslation, assessments_attempt, "
                           "practice_topicpractice, practice_practicetask, practice_practicetasktranslation, "
                           "practice_practicesubmission IN SHARE ROW EXCLUSIVE MODE")
        candidates = Topic.objects.filter(Q(curriculum_code__in=codes) | Q(translations__title__in=titles))
        roots = list(Topic.objects.select_for_update().filter(pk__in=candidates.values("pk")).order_by("pk"))
        if not roots and create and expected is None:
            for name in ("python1", "python2"):
                imported = import_course(database, confirmed=True, course=name)
                require(imported.created)
                roots.append(Topic.objects.get(pk=imported.topic_id))
            expected = tuple((topic.pk, topic.revision) for topic in roots)
        else:
            require(len(roots) == 2)
            by_code = {topic.curriculum_code: topic for topic in roots}
            if set(by_code) == {"PYTHON_CORE", "PYTHON2_MERGED"}:
                first, second = by_code["PYTHON_CORE"], by_code["PYTHON2_MERGED"]
                require(expected is None or tuple(key for key, _ in expected) == (first.pk, second.pk))
                if upgrade is not None:
                    pk, revision, fingerprint = upgrade
                    require(first.pk == pk and first.revision in (revision, revision + 1)
                            and baseline_key(first, second, core, target, revision) == fingerprint,
                            "unexpected_upgrade_baseline")
                    if first.revision == revision:
                        before = verify_result(first, second, core, two)
                        apply_release(first, core, target)
                        require(first.revision == revision + 1 and before == verify_result(first, second, target, two))
                        return "upgraded", *before
                return "unchanged", *verify_result(first, second, target, two)
            require(not create and set(by_code) == {"PYTHON1", "PYTHON2"})
            roots = [by_code["PYTHON1"], by_code["PYTHON2"]]
        require(expected == tuple((topic.pk, topic.revision) for topic in roots), "unexpected_roots_or_revision")
        for topic, original in zip(roots, (one, two), strict=True):
            require(topic.status == "published" and topic.assessment_mode == "sectioned")
            require(stored_pack(topic) == original)
        validate_history(roots)
        first, second = roots
        section_ids = tuple(pk for root in roots for pk in root.sections.values_list("pk", flat=True))
        with edit_topics(dict(expected), using=connection.alias) as locked:
            move_children(locked[first.pk], locked[second.pk], core)
        first.refresh_from_db()
        second.refresh_from_db()
        result = verify_result(first, second, core, two)
        require(result[1] == section_ids)
        if target != core:
            apply_release(first, core, target)
            require(result == verify_result(first, second, target, two))
        return ("created" if create else "merged"), *result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--inspect", action="store_true")
    mode.add_argument("--upgrade", nargs=3, metavar=("ID", "REVISION", "FINGERPRINT"))
    mode.add_argument("--create", action="store_true")
    mode.add_argument("--merge", type=int, nargs=4, metavar=("ID1", "REV1", "ID2", "REV2"))
    parser.add_argument("--database")
    parser.add_argument("--confirm", action="store_true")
    args = parser.parse_args()
    try:
        if args.check:
            counts = sizes(current_pack(source_packs()[2]))
            print(f"PYTHON_CORE=VALID sections=6 questions={sum(counts['questions'])} "
                  f"tasks={sum(counts['tasks'])} terms={counts['terms']}")
            return 0
        os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
        import django
        django.setup()
        if args.inspect:
            print("PYTHON_CORE=BASE", *inspect_base(args.database))
            return 0
        expected = (tuple(args.merge[:2]), tuple(args.merge[2:])) if args.merge else None
        upgrade = (int(args.upgrade[0]), int(args.upgrade[1]), args.upgrade[2]) if args.upgrade else None
        state, pk, ids = consolidate(args.database, confirmed=args.confirm, create=args.create,
                                     expected=expected, upgrade=upgrade)
        print(f"PYTHON_CORE={state} topic_id={pk} sections={ids}")
        return 0
    except CourseImportError as error:
        print("PYTHON_CORE=REFUSED code=" + error.code)
    except Exception:
        print("PYTHON_CORE=UNVERIFIED inspect database before retry")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
