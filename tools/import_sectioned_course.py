"""Explicit additive import of allowlisted courses; no code execution or overwrites."""

import argparse
from dataclasses import dataclass
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "content/courses/python1/course.json"
COURSE_CODES = {"python1": "PYTHON1", "python2": "PYTHON2"}
LANGUAGES = {"ru", "en"}


class CourseImportError(ValueError):
    def __init__(self, code):
        self.code = code
        super().__init__(code)


def course_code(course="python1"):
    if not isinstance(course, str) or course not in COURSE_CODES:
        raise CourseImportError("unsupported_course")
    return COURSE_CODES[course]


def course_source(course="python1"):
    course_code(course)
    return ROOT / "content" / "courses" / course / "course.json"


def keys(value, expected):
    if not isinstance(value, dict) or set(value) != set(expected):
        raise CourseImportError("invalid_source_schema")


def text(value, *, empty=False, limit=200_000):
    if not isinstance(value, str) or len(value) > limit or "\0" in value or not empty and not value.strip():
        raise CourseImportError("invalid_source_text")
    try:
        value.encode("utf-8")
    except UnicodeError:
        raise CourseImportError("invalid_source_text") from None


def translations(value, fields):
    keys(value, LANGUAGES)
    for row in value.values():
        keys(row, fields)
        for field in fields:
            text(row[field])


def ordered(rows):
    if not isinstance(rows, list) or not rows:
        raise CourseImportError("invalid_source_list")
    last = 0
    for row in rows:
        if not isinstance(row, dict) or type(row.get("position")) is not int or not last < row["position"] < 2**31:
            raise CourseImportError("invalid_source_order")
        last = row["position"]
    return rows


def validate_pack(pack, *, course="python1"):
    keys(pack, {"schema", "code", "review_status", "titles", "terms", "sections"})
    if pack["schema"] != "qil-sectioned-course-v1" or pack["code"] != course_code(course) or pack["review_status"] != "approved":
        raise CourseImportError("source_not_approved")
    keys(pack["titles"], LANGUAGES)
    for title in pack["titles"].values():
        text(title, limit=500)
    for term in ordered(pack["terms"]):
        keys(term, {"position", "translations"})
        translations(term["translations"], {"name", "definition"})
    sections = ordered(pack["sections"])
    if [row.get("code") for row in sections] != ["P1", "P2", "P3"]:
        raise CourseImportError("invalid_sections")
    for section in sections:
        keys(section, {"code", "position", "translations", "questions", "tasks"})
        translations(section["translations"], {"title", "article_body"})
        if len(section["questions"]) != 15 or len(section["tasks"]) != 5:
            raise CourseImportError("incomplete_section_activities")
        validate_activities(section)
    return pack


def validate_activities(section):
    from apps.practice.checking import normalize_answer
    for question in ordered(section["questions"]):
        keys(question, {"position", "question_type", "translations", "choices"})
        translations(question["translations"], {"text"})
        choices = ordered(question["choices"])
        if len(choices) < 2:
            raise CourseImportError("invalid_choices")
        for choice in choices:
            keys(choice, {"position", "is_correct", "translations"})
            if type(choice["is_correct"]) is not bool:
                raise CourseImportError("invalid_choices")
            translations(choice["translations"], {"text"})
        correct = sum(row["is_correct"] for row in choices)
        if question["question_type"] not in {"single_choice", "multiple_choice"} or (
            correct != 1 if question["question_type"] == "single_choice" else correct < 2
        ):
            raise CourseImportError("invalid_question_key")
    for task in ordered(section["tasks"]):
        keys(task, {"position", "source_type", "source_text", "input_data", "environment", "output_spec", "expected_answer", "normalization_mode", "translations"})
        translations(task["translations"], {"title", "prompt"})
        if task["source_type"] != "python" or "3.14" not in task["environment"]:
            raise CourseImportError("invalid_python_environment")
        for field in ("source_text", "environment", "output_spec"):
            text(task[field])
        text(task["input_data"], empty=True)
        text(task["expected_answer"], empty=True, limit=5000)
        if normalize_answer(task["expected_answer"], task["normalization_mode"]) != task["expected_answer"]:
            raise CourseImportError("noncanonical_answer")


def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise CourseImportError("duplicate_json_key")
        result[key] = value
    return result


def approved_pack(source=None, *, course="python1"):
    selected = course_source(course)
    try:
        path = selected if source is None else Path(source)
        if path.is_symlink() or path.stat().st_size > 5_000_000:
            raise CourseImportError("invalid_source_file")
        return validate_pack(json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=_object), course=course)
    except (OSError, UnicodeError, json.JSONDecodeError):
        raise CourseImportError("invalid_source_file") from None


def _translations(rows, fields):
    return {row.language: {field: getattr(row, field) for field in fields} for row in rows}


def stored_pack(topic):
    """Compare actual public and private content, not a remembered import checksum."""
    from django.core.exceptions import ObjectDoesNotExist
    try:
        config = topic.practice
    except ObjectDoesNotExist:
        raise CourseImportError("content_conflict") from None
    if config.practice_kind != "single_correct_answer":
        raise CourseImportError("content_conflict")
    sections = []
    count = 6 if topic.curriculum_code == "PYTHON_CORE" else 3
    for index, section in enumerate(topic.sections.order_by("position", "pk"), 1):
        code = f"P{index}"
        if section.status != "published":
            raise CourseImportError("content_conflict")
        questions = []
        for question in section.questions.order_by("position", "pk"):
            if question.topic_id != topic.pk:
                raise CourseImportError("content_conflict")
            questions.append({"position": question.position, "question_type": question.question_type,
                "translations": _translations(question.translations.all(), ("text",)),
                "choices": [{"position": choice.position, "is_correct": choice.is_correct,
                    "translations": _translations(choice.translations.all(), ("text",))} for choice in question.choices.all()]})
        tasks = []
        for task in section.practice_tasks.order_by("position", "pk"):
            if task.status != "published" or task.topic_practice.topic_id != topic.pk:
                raise CourseImportError("content_conflict")
            tasks.append({**{field: getattr(task, field) for field in ("position", "source_type", "source_text", "input_data", "environment", "output_spec", "expected_answer", "normalization_mode")},
                "translations": _translations(task.translations.all(), ("title", "prompt"))})
        sections.append({"code": code, "position": section.position, "translations": _translations(section.translations.all(), ("title", "article_body")), "questions": questions, "tasks": tasks})
    # Core releases have pinned variable sizes. Each caller also compares the full projection.
    for row in sections:
        sizes = len(row["questions"]), len(row["tasks"])
        if sizes[0] < 15 or sizes[1] < 5 or (count == 3 and sizes != (15, 5)):
            raise CourseImportError("content_conflict")
    if (len(sections) != count or topic.questions.count() != sum(len(row["questions"]) for row in sections)
            or config.tasks.count() != sum(len(row["tasks"]) for row in sections)
            or topic.interviewer_questions.exists()):
        raise CourseImportError("content_conflict")
    return {"schema": "qil-sectioned-course-v1", "code": topic.curriculum_code, "review_status": "approved",
        "titles": {row.language: row.title for row in topic.translations.all()},
        "terms": [{"position": term.position, "translations": _translations(term.translations.all(), ("name", "definition"))} for term in topic.terms.all()], "sections": sections}


@dataclass(frozen=True)
class CourseResult:
    topic_id: int
    section_ids: tuple
    created: bool


def check_target(database, confirmed):
    from django.db import connection
    from django.db.migrations.loader import MigrationLoader
    config = connection.settings_dict
    if confirmed is not True or database != config["NAME"] or database == "postgres" or connection.vendor != "postgresql" or config["HOST"] not in {"localhost", "127.0.0.1", "::1"}:
        raise CourseImportError("local_database_confirmation_required")
    with connection.cursor() as cursor:
        cursor.execute("SELECT current_database()")
        if cursor.fetchone()[0] != database:
            raise CourseImportError("database_identity_mismatch")
    loader = MigrationLoader(connection)
    loader.check_consistent_history(connection)
    if any(node not in loader.applied_migrations for leaf in loader.graph.leaf_nodes() for node in loader.graph.forwards_plan(leaf)):
        raise CourseImportError("migrations_pending")


def append_terms(topic, terms):
    from apps.learning.models import Term, TermTranslation
    for row in terms:
        term = Term.objects.create(topic=topic, position=row["position"])
        for language, fields in row["translations"].items():
            TermTranslation.objects.create(term=term, language=language, **fields)


def append_activities(topic, config, section, questions, tasks):
    from django.db import models
    from apps.assessments.models import Question, QuestionTranslation, Choice, ChoiceTranslation
    from apps.practice.models import PracticeTask, PracticeTaskTranslation
    for item in questions:
        question = Question.objects.create(topic=topic, section=section, position=item["position"], question_type=item["question_type"])
        for language, fields in item["translations"].items():
            QuestionTranslation.objects.create(question=question, language=language, **fields)
        for answer in item["choices"]:
            choice = Choice.objects.create(question=question, position=answer["position"], is_correct=answer["is_correct"])
            for language, fields in answer["translations"].items():
                ChoiceTranslation.objects.create(choice=choice, language=language, **fields)
    for item in tasks:
        fields = {key: value for key, value in item.items() if key != "translations"}
        task = PracticeTask(topic_practice=config, section=section, status="published", **fields)
        models.Model.save(task)
        for language, fields in item["translations"].items():
            models.Model.save(PracticeTaskTranslation(task=task, language=language, **fields))


def import_course(database, *, confirmed=False, source=None, course="python1"):
    from django.db import connection, models, transaction
    from django.db.models import Q
    from apps.learning.changes import edit_topics
    from apps.learning.models import Topic, TopicTranslation, TopicSection, TopicSectionTranslation
    from apps.practice.models import TopicPractice
    pack = approved_pack(source, course=course)
    check_target(database, confirmed)
    with transaction.atomic():
        with connection.cursor() as cursor:
            cursor.execute("SELECT pg_advisory_xact_lock(hashtext(%s))", ("qil-course:" + pack["code"],))
        if Topic.objects.filter(curriculum_code__in=("PYTHON_CORE", "PYTHON2_MERGED")).exists():
            raise CourseImportError("courses_consolidated")
        candidate_ids = set(Topic.objects.filter(Q(curriculum_code=pack["code"]) | Q(translations__title__in=pack["titles"].values())).values_list("pk", flat=True))
        matches = list(Topic.objects.select_for_update().filter(pk__in=candidate_ids).order_by("pk"))
        if matches:
            if len(matches) != 1 or matches[0].assessment_mode != "sectioned" or matches[0].status != "published" or stored_pack(matches[0]) != pack:
                raise CourseImportError("content_conflict")
            return CourseResult(matches[0].pk, tuple(matches[0].sections.values_list("pk", flat=True)), False)
        topic = Topic.objects.create(assessment_mode="sectioned", curriculum_code=pack["code"])
        with edit_topics({topic.pk: topic.revision}, using=connection.alias) as roots:
            for language, title in pack["titles"].items():
                TopicTranslation.objects.create(topic=topic, language=language, title=title)
            append_terms(topic, pack["terms"])
            config = TopicPractice(topic=topic)
            models.Model.save(config)
            for row in pack["sections"]:
                section = TopicSection(topic=topic, position=row["position"], status="published")
                models.Model.save(section)
                for language, fields in row["translations"].items():
                    models.Model.save(TopicSectionTranslation(section=section, language=language, **fields))
                append_activities(topic, config, section, row["questions"], row["tasks"])
            roots[topic.pk].status = "published"
        return CourseResult(topic.pk, tuple(topic.sections.values_list("pk", flat=True)), True)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Explicitly import a reviewed allowlisted course; never overwrite existing content")
    parser.add_argument("--course", choices=tuple(COURSE_CODES), default="python1")
    parser.add_argument("--validate-only", action="store_true")
    parser.add_argument("--database")
    parser.add_argument("--confirm-import", action="store_true")
    args = parser.parse_args(argv)
    import os
    sys.path.insert(0, str(ROOT / "backend"))
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
    try:
        import django
        django.setup()
        if args.validate_only:
            approved_pack(course=args.course)
            print("COURSE_IMPORT=VALID sections=3 questions=45 tasks=15" + (" course=PYTHON2" if args.course == "python2" else ""))
            return 0
        result = import_course(args.database, confirmed=args.confirm_import, course=args.course)
    except CourseImportError as error:
        print("COURSE_IMPORT=FAIL code=" + error.code)
        return 1
    except Exception:
        print("COURSE_IMPORT=FAIL code=import_outcome_unverified; inspect current database state before retry")
        return 1
    print(f"COURSE_IMPORT=PASS state={'created' if result.created else 'unchanged'} topic_id={result.topic_id} sections=3 questions=45 tasks=15" + (" course=PYTHON2" if args.course == "python2" else ""))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
