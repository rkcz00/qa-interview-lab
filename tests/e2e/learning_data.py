"""Seed/inspect only the owning E2E database; never a development database."""

import json
import os
from pathlib import Path
import re
import sys


def main():
    database, action, *ids = sys.argv[1:]
    if not re.fullmatch(r"test_qil006_[0-9a-f]{32}", database) or os.environ.get("POSTGRES_DB") != database:
        raise RuntimeError("Expected the owning disposable database")
    if action not in {"create", "cleanup", "draft", "revise_draft", "long_article", "three_questions", "sections", "info", "interviewer_one", "interviewer_questions"} or any(not value.isascii() or not value.isdigit() for value in ids):
        raise RuntimeError("Invalid fixture action")
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "backend"))
    import django
    django.setup()
    from django.db import connection, models, transaction
    from apps.learning.models import Language, Term, TermTranslation, Topic, TopicStatus, TopicTranslation, TopicSection, TopicSectionTranslation
    from apps.learning.changes import edit_topics
    from apps.learning.tests.test_content import create_bilingual_topic
    from apps.assessments.models import Attempt, AttemptStatus, Choice, ChoiceTranslation, Question, QuestionTranslation, TopicProgress, TopicSectionProgress

    with connection.cursor() as cursor:
        cursor.execute("SELECT current_database()")
        if cursor.fetchone()[0] != database:
            raise RuntimeError("Wrong fixture database")
    with transaction.atomic():
        if action == "create":
            topics = []
            for index in range(2):
                topic = create_bilingual_topic()
                for language in Language.values:
                    TopicTranslation.objects.filter(topic=topic, language=language).update(
                        title=("Основы тестирования" if index == 0 else "Автоматизация") if language == "ru" else
                              ("Testing foundations" if index == 0 else "Automation"),
                    )
                    translation = topic.sections.get().translations.get(language=language)
                    translation.article_body = ("Проверяйте требования и риски.\n\n" if language == "ru" else "Check requirements and risks.\n\n") + '<script>window.qilInjected=true</script>\n<img src="missing" onerror="window.qilInjected=true">'
                    translation.save(expected_revision=topic.revision)
                    topic.refresh_from_db()
                extra = Term.objects.create(topic=topic, position=10)
                for language in Language.values:
                    TermTranslation.objects.create(term=extra, language=language,
                        name="Оракул" if language == "ru" else "Oracle", definition="Источник ожиданий" if language == "ru" else "Expected behavior source")
                    for term in topic.terms.exclude(pk=extra.pk):
                        TermTranslation.objects.filter(term=term, language=language).update(
                            name=("Риск" if term.position == 10 else "Качество") if language == "ru" else
                                 ("Risk" if term.position == 10 else "Quality"),
                            definition="Учитывайте контекст." if language == "ru" else "Consider the context.",
                        )
                topic.status = TopicStatus.PUBLISHED
                topic.save(update_fields=("status",))
                topics.append(str(topic.pk))
            draft = Topic.objects.create()
            TopicTranslation.objects.create(topic=draft, language="ru", title="Невидимый черновик", article_body="Draft content")
            result = {"first": topics[0], "second": topics[1], "draft": str(draft.pk), "ids": [*topics, str(draft.pk)]}
        elif action == "cleanup":
            Attempt.objects.filter(topic_id__in=ids).delete()
            TopicSectionProgress.objects.filter(section__topic_id__in=ids).delete()
            TopicProgress.objects.filter(topic_id__in=ids).delete()
            Topic.objects.filter(pk__in=ids).delete()
            result = {"cleanup": "PASS"}
        elif action == "draft":
            for topic in Topic.objects.filter(pk__in=ids):
                topic.status = TopicStatus.DRAFT
                topic.save(update_fields=("status",))
            result = {"draft": "PASS"}
        elif action == "three_questions":
            topics = list(Topic.objects.filter(pk__in=ids))
            if not ids or len(topics) != len(set(ids)) or any(topic.questions.count() != 2 for topic in topics):
                raise RuntimeError("Third question requires owned two-question topics")
            with edit_topics({topic.pk: topic.revision for topic in topics}, using="default") as locked:
                for topic in locked.values():
                    # A real content-height change moves the second click off Answer.
                    first = topic.questions.order_by("position", "id").first()
                    for translation in first.translations.all():
                        translation.text = (translation.language + " question 10 — ") + ("Context for the question. " * 20)
                        translation.save(update_fields=("text",))
                    question = Question.objects.create(topic=topic, question_type="single_choice", position=30)
                    for language in Language.values:
                        QuestionTranslation.objects.create(question=question, language=language, text=language + " question 30")
                    for position in (10, 20, 30):
                        choice = Choice.objects.create(question=question, position=position, is_correct=position == 10)
                        for language in Language.values:
                            ChoiceTranslation.objects.create(choice=choice, language=language, text=language + " choice " + str(position))
            result = {"three_questions": "PASS"}
        elif action == "sections":
            topics = list(Topic.objects.filter(pk__in=ids))
            if not ids or len(topics) != len(set(ids)) or any(topic.sections.count() != 1 for topic in topics):
                raise RuntimeError("Sections require owned single-section topics")
            with edit_topics({topic.pk: topic.revision for topic in topics}, using="default") as locked:
                for topic in locked.values():
                    first = topic.sections.get()
                    second = TopicSection(topic=topic, position=20, status="published")
                    models.Model.save(second)
                    draft = TopicSection(topic=topic, position=30)
                    models.Model.save(draft)
                    for index, section in enumerate((first, second), 1):
                        for language in Language.values:
                            title = ("Раздел " if language == "ru" else "Section ") + str(index)
                            paragraph = "Исследуйте требования и риски. Проверяйте границы и фиксируйте наблюдения." if language == "ru" else "Explore requirements and risks. Check boundaries and record observations."
                            body = "\n\n".join([paragraph] * 20)
                            if section.pk == first.pk:
                                translation = section.translations.get(language=language)
                                translation.title, translation.article_body = title, body
                            else:
                                translation = TopicSectionTranslation(section=section, language=language, title=title, article_body=body)
                            models.Model.save(translation)
                    models.Model.save(TopicSectionTranslation(section=draft, language="ru", title="Hidden draft section", article_body="Never public"))
            result = {"sections": [str(first.pk), str(second.pk)], "draft_section": str(draft.pk)}
        elif action in {"interviewer_one", "interviewer_questions"}:
            from apps.learning.tests.test_interviewer_questions import seed_interviewer_questions
            topics = list(Topic.objects.filter(pk__in=ids))
            if not ids or len(topics) != len(set(ids)) or any(topic.interviewer_questions.exists() for topic in topics):
                raise RuntimeError("Oral questions require owned topics without existing oral content")
            for topic in topics:
                seed_interviewer_questions(topic, 1 if action == "interviewer_one" else 3)
            result = {"interviewer_questions": "PASS"}
        elif action == "long_article":
            topics = list(Topic.objects.filter(pk__in=ids))
            if not ids or len(topics) != len(set(ids)):
                raise RuntimeError("Long article requires owned topics")
            with edit_topics({topic.pk: topic.revision for topic in topics}, using="default") as locked:
                for topic in locked.values():
                    for language in Language.values:
                        paragraph = ("Исследуйте требования и риски. Класс эквивалентности помогает выбрать примеры, "
                                     "а граничное значение — проверить переход между допустимыми и недопустимыми данными. "
                                     "Фиксируйте наблюдения и сравнивайте фактический результат с ожидаемым.") if language == "ru" else (
                                     "Explore requirements and risks. An equivalence class helps select examples, "
                                     "while a boundary value tests the transition between valid and invalid data. "
                                     "Record observations and compare actual behavior with the expected result.")
                        body = "\n\n".join([paragraph] * 12) + "\n\nhttps://example.invalid/" + "long-example-" * 24
                        translation = topic.sections.get().translations.get(language=language)
                        translation.article_body = body
                        models.Model.save(translation, update_fields=("article_body",))
            result = {"long_article": "PASS"}
        elif action == "revise_draft":
            topics = list(Topic.objects.filter(pk__in=ids))
            if len(topics) != len(set(ids)) or any(topic.status != TopicStatus.DRAFT for topic in topics):
                raise RuntimeError("Revision requires owned Draft topics")
            with edit_topics({topic.pk: topic.revision for topic in topics}, using="default") as locked:
                for topic in locked.values():
                    for language in Language.values:
                        revised = "Изменено после начала попытки" if language == "ru" else "Revised after the attempt started"
                        TopicTranslation.objects.filter(topic=topic, language=language).update(title=revised)
                        translation = topic.sections.get().translations.get(language=language)
                        translation.title = translation.article_body = revised
                        models.Model.save(translation, update_fields=("title", "article_body"))
                        QuestionTranslation.objects.filter(question__topic=topic, language=language).update(text=revised)
                        ChoiceTranslation.objects.filter(choice__question__topic=topic, language=language).update(text=revised)
            result = {"revised": "PASS"}
        else:
            result = {"read_count": TopicProgress.objects.filter(topic_id__in=ids).count(),
                      "attempt_count": Attempt.objects.filter(topic_id__in=ids).count(),
                      "submitted_count": Attempt.objects.filter(topic_id__in=ids, status=AttemptStatus.SUBMITTED).count()}
    connection.close()
    print(json.dumps(result))


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print("LEARNING_FIXTURE=FAIL " + type(error).__name__, file=sys.stderr)
        raise SystemExit(1)
