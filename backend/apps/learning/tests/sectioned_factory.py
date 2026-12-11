"""Synthetic sectioned course for isolated PostgreSQL/API/browser tests only."""

from django.db import models, transaction

from apps.assessments.models import Choice, ChoiceTranslation, Question, QuestionTranslation
from apps.learning.changes import edit_topics
from apps.learning.models import Topic, TopicSection, TopicSectionTranslation, TopicTranslation, Term, TermTranslation
from apps.practice.models import PracticeTask, PracticeTaskTranslation, TopicPractice


def create_sectioned_topic(*, sections=3, questions=15, tasks=5):
    with transaction.atomic():
        topic = Topic.objects.create(assessment_mode="sectioned")
        with edit_topics({topic.pk: topic.revision}, using="default"):
            for language in ("ru", "en"):
                TopicTranslation.objects.create(topic=topic, language=language,
                    title="Python 1: учебные разделы" if language == "ru" else "Python 1: study sections")
            term = Term.objects.create(topic=topic, position=10)
            for language in ("ru", "en"):
                TermTranslation.objects.create(term=term, language=language, name="int", definition="Целое число" if language == "ru" else "An integer")
            config = TopicPractice(topic=topic)
            models.Model.save(config)
            for index in range(sections):
                section = TopicSection(topic=topic, position=(index + 1) * 10, status="published")
                models.Model.save(section)
                for language in ("ru", "en"):
                    title = ("Раздел " if language == "ru" else "Section ") + str(index + 1)
                    body = ("## Пример\n\nПрочитайте код и определите вывод.\n\n" if language == "ru" else "## Example\n\nRead the code and determine the output.\n\n")
                    body += "```python\nprint(2)\n```\n\n| Expression | Type |\n| --- | --- |\n| `2` | `int` |\n\n- Python 3.14\n- stdout\n\n<script>window.qilInjected=true</script>"
                    models.Model.save(TopicSectionTranslation(section=section, language=language, title=title, article_body=body))
                for number in range(questions):
                    multiple = number % 2 == 1
                    question = Question.objects.create(topic=topic, section=section, position=(number + 1) * 10,
                        question_type="multiple_choice" if multiple else "single_choice")
                    for language in ("ru", "en"):
                        QuestionTranslation.objects.create(question=question, language=language,
                            text=("Выберите целые числа " if language == "ru" else "Select integers ") + str(number + 1))
                    for choice_number in range(3):
                        choice = Choice.objects.create(question=question, position=(choice_number + 1) * 10,
                            is_correct=choice_number == 0 or multiple and choice_number == 1)
                        for language in ("ru", "en"):
                            ChoiceTranslation.objects.create(choice=choice, language=language, text=("2", "3", "None")[choice_number])
                for number in range(tasks):
                    task = PracticeTask(topic_practice=config, section=section, position=(number + 1) * 10, status="published",
                        source_type="python", source_text=f"print({number + 2})", environment="Python 3.14", output_spec="stdout, LF", expected_answer=str(number + 2))
                    models.Model.save(task)
                    for language in ("ru", "en"):
                        models.Model.save(PracticeTaskTranslation(task=task, language=language,
                            title=("Задача " if language == "ru" else "Task ") + str(number + 1),
                            prompt="Введите вывод программы." if language == "ru" else "Enter the program output."))
        topic.refresh_from_db()
        topic.status = "published"
        topic.save()
        return topic
