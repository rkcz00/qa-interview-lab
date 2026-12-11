from apps.learning.models import require_translations

from .scoring import QuestionKey, grade_answers


class IncompleteAnswers(ValueError):
    """A first submit must contain a nonempty selection for every snapshot question."""


def _texts_by_language(translations, field):
    rows = list(translations)
    require_translations(rows, fields=(field,), label="Attempt snapshot")
    return {row.language: getattr(row, field) for row in rows}


def build_snapshot(topic, section=None):
    """Capture the score keys and both languages while the topic row is locked."""
    questions = []
    rows = topic.questions.all() if section is None else topic.questions.filter(section=section)
    for question in rows:
        key = QuestionKey.from_question(question)
        questions.append({
            "question_id": key.question_id,
            "question_type": key.question_type,
            "position": question.position,
            "texts": _texts_by_language(question.translations.all(), "text"),
            "choices": [
                {
                    "choice_id": str(choice.pk),
                    "position": choice.position,
                    "texts": _texts_by_language(choice.translations.all(), "text"),
                    "is_correct": str(choice.pk) in key.correct_choice_ids,
                }
                for choice in question.choices.all()
            ],
        })
    if not questions:
        raise ValueError("An attempt requires at least one question.")

    snapshot = {
        "topic_id": str(topic.pk),
        "topic_titles": _texts_by_language(topic.translations.all(), "title"),
        "questions": questions,
    }
    if section is not None:
        snapshot.update(section_id=str(section.pk), section_titles=_texts_by_language(section.translations.all(), "title"))
    return snapshot


def grade_snapshot(snapshot, answers):
    questions = (
        QuestionKey(
            question_id=question["question_id"],
            question_type=question["question_type"],
            choice_ids=frozenset(choice["choice_id"] for choice in question["choices"]),
            correct_choice_ids=frozenset(
                choice["choice_id"] for choice in question["choices"] if choice["is_correct"]
            ),
        )
        for question in snapshot["questions"]
    )
    return grade_answers(questions, answers)


def grade_initial_snapshot(snapshot, answers):
    """Keep structural validation first and leave historical scoring unchanged."""
    if isinstance(answers, list):
        answers = [
            {**answer, "choice_ids": []}
            if isinstance(answer, dict) and answer.keys() == {"question_id"} else answer
            for answer in answers
        ]
    normalized, result = grade_snapshot(snapshot, answers)
    if any(not answer["choice_ids"] for answer in normalized):
        raise IncompleteAnswers()
    return normalized, result
