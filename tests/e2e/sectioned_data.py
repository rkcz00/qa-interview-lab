"""Own sectioned fixtures only in the harness's random temporary database."""

import json
import os
from pathlib import Path
import re
import sys


def main():
    database, action, *ids = sys.argv[1:]
    if not re.fullmatch(r"test_qil006_[0-9a-f]{32}", database) or os.environ.get("POSTGRES_DB") != database:
        raise RuntimeError("Wrong fixture database")
    root = Path(__file__).resolve().parents[2]
    sys.path[:0] = [str(root), str(root / "backend")]
    import django
    django.setup()
    from django.db import connection, models, transaction
    from apps.learning.models import Topic
    from apps.assessments.models import Attempt, Question, TopicProgress, TopicSectionProgress
    from apps.practice.models import PracticeTask, TopicPractice, PracticeSubmission
    with connection.cursor() as cursor:
        cursor.execute("SELECT current_database()")
        if cursor.fetchone()[0] != database:
            raise RuntimeError("Wrong actual fixture database")
    if action == "core" and not ids:
        from tools.python_core import consolidate
        state, pk, sections = consolidate(database, confirmed=True, create=True)
        if state != "created":
            raise RuntimeError("Fixture must own both roots")
        archive = Topic.objects.get(curriculum_code="PYTHON2_MERGED")
        task = PracticeTask.objects.filter(section_id=sections[3]).first()
        result = {"id": str(pk), "archive": str(archive.pk), "task": str(task.pk),
                  "sections": [str(key) for key in sections]}
    elif action in {"create", "course"} and not ids:
        if action == "course":
            from tools.import_sectioned_course import import_course
            result = import_course(database, confirmed=True)
            if not result.created:
                raise RuntimeError("Fixture must own a new course")
            topic = Topic.objects.get(pk=result.topic_id)
        else:
            from apps.learning.tests.sectioned_factory import create_sectioned_topic
            topic = create_sectioned_topic()
        result = {"id": str(topic.pk), "sections": [str(pk) for pk in topic.sections.values_list("pk", flat=True)]}
    elif action == "cleanup" and len(ids) == 1 and ids[0].isdigit():
        with transaction.atomic():
            topic = Topic.objects.get(pk=ids[0], assessment_mode="sectioned")
            PracticeSubmission.objects.filter(task__topic_practice__topic=topic).delete()
            Attempt.objects.filter(topic=topic).delete()
            TopicSectionProgress.objects.filter(section__topic=topic).delete()
            TopicProgress.objects.filter(topic=topic).delete()
            Question.objects.filter(topic=topic).delete()
            for task in PracticeTask.objects.filter(topic_practice__topic=topic):
                models.Model.delete(task)
            for config in TopicPractice.objects.filter(topic=topic):
                models.Model.delete(config)
            topic.delete()
        result = {"cleanup": "PASS"}
    else:
        raise RuntimeError("Invalid fixture action")
    connection.close()
    print(json.dumps(result))


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print("SECTIONED_FIXTURE=FAIL " + type(error).__name__, file=sys.stderr)
        raise SystemExit(1)
