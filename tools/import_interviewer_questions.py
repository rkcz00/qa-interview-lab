"""Explicit, additive import of editorially approved oral questions; never migrates."""

import argparse
from dataclasses import dataclass
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "docs/DEMO_INTERVIEWER_QUESTIONS.json"
LANGUAGES = {"ru", "en"}


class InterviewerImportError(ValueError):
    def __init__(self, code):
        self.code = code
        super().__init__(code)


@dataclass(frozen=True)
class ImportResult:
    topic_id: int
    question_count: int
    revision: int
    created: bool


def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise InterviewerImportError("duplicate_json_key")
        result[key] = value
    return result


def _keys(value, expected):
    if not isinstance(value, dict) or set(value) != expected:
        raise InterviewerImportError("invalid_source_schema")


def _texts(value):
    _keys(value, LANGUAGES)
    for text in value.values():
        if not isinstance(text, str) or not text.strip() or "\0" in text:
            raise InterviewerImportError("invalid_translation")
        try:
            text.encode("utf-8")
        except UnicodeError:
            raise InterviewerImportError("invalid_translation") from None


def validate_data(data):
    _keys(data, {"source_status", "topic", "questions"})
    if data["source_status"] != "editorially_approved":
        raise InterviewerImportError("source_not_approved")
    _keys(data["topic"], {"title"})
    _texts(data["topic"]["title"])
    if not isinstance(data["questions"], list) or not data["questions"]:
        raise InterviewerImportError("invalid_questions")
    previous = 0
    for question in data["questions"]:
        _keys(question, {"position", "translations"})
        position = question["position"]
        if type(position) is not int or not previous < position <= 2**31 - 1:
            raise InterviewerImportError("invalid_position")
        _texts(question["translations"])
        previous = position
    return data


def approved_data(source=SOURCE):
    try:
        path = Path(source)
        if path.is_symlink() or path.stat().st_size > 1_000_000:
            raise InterviewerImportError("invalid_source_file")
        content = path.read_bytes()
        if len(content) > 1_000_000:
            raise InterviewerImportError("invalid_source_file")
        return validate_data(json.loads(content.decode("utf-8-sig"), object_pairs_hook=_object))
    except (OSError, UnicodeError, json.JSONDecodeError):
        raise InterviewerImportError("invalid_source_file") from None


def _require_database(database, confirmed):
    from django.db import connection
    from django.db.migrations.loader import MigrationLoader

    config = connection.settings_dict
    if confirmed is not True or not database or database == "postgres" or config["NAME"] != database:
        raise InterviewerImportError("database_confirmation_required")
    if connection.vendor != "postgresql" or config["HOST"] not in {"127.0.0.1", "localhost", "::1"}:
        raise InterviewerImportError("local_postgresql_required")
    with connection.cursor() as cursor:
        cursor.execute("SELECT current_database()")
        if cursor.fetchone()[0] != database:
            raise InterviewerImportError("database_identity_mismatch")
    loader = MigrationLoader(connection)
    loader.check_consistent_history(connection)
    required = {("learning", "0004_interviewer_questions"), ("assessments", "0005_topic_section_progress")}
    if not required.issubset(loader.applied_migrations) or any(
        node not in loader.applied_migrations
        for leaf in loader.graph.leaf_nodes() for node in loader.graph.forwards_plan(leaf)
    ):
        # Never calls migrate or invents provenance; the operator must resolve its guard.
        raise InterviewerImportError("migrations_pending")


def _matching_topic(titles):
    from django.db.models import Q
    from apps.learning.models import Topic, TopicTranslation

    candidates = set(TopicTranslation.objects.filter(
        Q(language="ru", title=titles["ru"]) | Q(language="en", title=titles["en"])
    ).values_list("topic_id", flat=True))
    if len(candidates) != 1:
        raise InterviewerImportError("topic_not_unique")
    topic = Topic.objects.filter(pk=candidates.pop()).first()
    if topic is None:
        raise InterviewerImportError("topic_not_unique")
    if dict(topic.translations.values_list("language", "title")) != titles:
        raise InterviewerImportError("topic_title_mismatch")
    return topic


def _existing_questions(topic):
    rows = []
    for question in topic.interviewer_questions.prefetch_related("translations"):
        translations = list(question.translations.all())
        if len(translations) != 2 or {row.language for row in translations} != LANGUAGES:
            raise InterviewerImportError("questions_conflict")
        rows.append({"position": question.position, "translations": {row.language: row.text for row in translations}})
    return rows


def import_interviewer_questions(database, *, expected_revision, confirmed=False, source=SOURCE):
    """The function accepts isolated test inputs; the operator CLI fixes SOURCE."""
    from django.db import connection, models, transaction
    from apps.learning.changes import InvalidRevision, edit_topics
    from apps.learning.models import InterviewerQuestion, InterviewerQuestionTranslation, Topic, TopicStatus

    if type(expected_revision) is not int or not 1 <= expected_revision <= 2**63 - 1:
        raise InvalidRevision()
    data = approved_data(source)
    _require_database(database, confirmed)
    topic = _matching_topic(data["topic"]["title"])
    with transaction.atomic(using=connection.alias):
        locked = Topic.objects.select_for_update().filter(pk=topic.pk).first()
        if locked is None:
            raise InterviewerImportError("topic_not_unique")
        # Recheck identity after waiting for the same lock used by Content Admin.
        if _matching_topic(data["topic"]["title"]).pk != locked.pk:
            raise InterviewerImportError("topic_not_unique")
        if locked.status != TopicStatus.PUBLISHED:
            raise InterviewerImportError("published_topic_required")
        existing = _existing_questions(locked)
        if existing:
            if existing != data["questions"]:
                raise InterviewerImportError("questions_conflict")
            # Read-only no-op also accepts the revision used by the original import.
            return ImportResult(locked.pk, len(existing), locked.revision, False)
        with edit_topics({locked.pk: expected_revision}, using=connection.alias) as topics:
            for item in data["questions"]:
                question = InterviewerQuestion(topic=locked, position=item["position"])
                question.full_clean(validate_unique=False, validate_constraints=False)
                models.Model.save(question, using=connection.alias)
                for language, text in item["translations"].items():
                    translation = InterviewerQuestionTranslation(question=question, language=language, text=text)
                    translation.full_clean(validate_unique=False, validate_constraints=False)
                    models.Model.save(translation, using=connection.alias)
        return ImportResult(locked.pk, len(data["questions"]), topics[locked.pk].revision, True)


def main(argv=None):
    """Report known rolled-back refusals separately from an unverified commit outcome."""
    parser = argparse.ArgumentParser(description="Explicitly add one approved question set to one existing Published topic")
    parser.add_argument("--database", required=True, help="Exact configured local PostgreSQL database name")
    parser.add_argument("--expected-revision", required=True, type=int)
    parser.add_argument("--confirm-import", action="store_true", required=True)
    arguments = parser.parse_args(argv)
    sys.path.insert(0, str(ROOT / "backend"))
    import os
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
    import django
    from django.core.exceptions import ImproperlyConfigured, ValidationError
    from django.db import DatabaseError
    known_business_errors = ()
    try:
        django.setup()
        from apps.learning.changes import EditConflict, IncompleteContent, InvalidRevision
        known_business_errors = (EditConflict, IncompleteContent, InvalidRevision)
        result = import_interviewer_questions(arguments.database, expected_revision=arguments.expected_revision,
            confirmed=arguments.confirm_import, source=SOURCE)
    except InterviewerImportError as error:
        code = error.code
    except ValidationError as error:
        code = error.error_code if isinstance(error, known_business_errors) else "import_outcome_unverified"
    except (ImproperlyConfigured, DatabaseError):
        code = "import_outcome_unverified"
    except Exception:
        # A connection can fail after PostgreSQL accepted COMMIT. Never claim rollback.
        code = "import_outcome_unverified"
    else:
        state = "created" if result.created else "unchanged"
        print(f"INTERVIEWER_IMPORT=PASS state={state} topic_id={result.topic_id} questions={result.question_count} revision={result.revision}")
        return 0
    if code == "import_outcome_unverified":
        print("INTERVIEWER_IMPORT=FAIL code=import_outcome_unverified; inspect current database state before retry")
    else:
        print(f"INTERVIEWER_IMPORT=FAIL code={code}; no partial import saved")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
