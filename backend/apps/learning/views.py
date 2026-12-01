import logging
from functools import wraps

from django.http import Http404, JsonResponse
from django.views.decorators.cache import never_cache
from rest_framework.exceptions import ValidationError

from config.api import authentication_required, error_response, method_not_allowed, pk_from_path

from .articles import legacy_article_body, read_sections
from .models import InterviewerQuestionTranslation, TermTranslation, Topic, TopicStatus, TopicTranslation
from .serializers import ArticleSerializer, InterviewerQuestionsSerializer, SectionsArticleSerializer, TermSerializer, TopicSummarySerializer, language_from_query


logger = logging.getLogger(__name__)


def _learner_read(view):
    @wraps(view)
    @never_cache
    def read(request, *args, **kwargs):
        if request.method != "GET":
            return method_not_allowed("GET")
        try:
            if not request.user.is_authenticated:
                return authentication_required()
            return JsonResponse({"data": view(request, *args, **kwargs)})
        except Http404:
            return error_response("not_found", "Topic not found.", 404)
        except ValidationError:
            return error_response("validation_error", "Invalid query parameters.", 400)
        except Exception as exc:
            logger.error("Learner content read failed (%s)", type(exc).__name__)
            return error_response("internal_error", "Content could not be loaded.", 500)

    return read


def _published_topic_id(topic_id):
    pk = pk_from_path(topic_id)
    if not Topic.objects.filter(pk=pk, status=TopicStatus.PUBLISHED).exists():
        raise Http404
    return pk


def _topic_translations(language):
    return TopicTranslation.objects.filter(topic__status=TopicStatus.PUBLISHED, language=language)


@_learner_read
def topic_catalog(request):
    translations = _topic_translations(language_from_query(request.GET)).only("topic_id", "title").order_by("topic_id")
    return TopicSummarySerializer(translations, many=True).data


@_learner_read
def topic_article(request, topic_id):
    article = read_sections(_published_topic_id(topic_id), language_from_query(request.GET))
    article["article_body"] = legacy_article_body(article.pop("sections"))
    return ArticleSerializer(article).data


@_learner_read
def topic_sections(request, topic_id):
    return SectionsArticleSerializer(read_sections(_published_topic_id(topic_id), language_from_query(request.GET))).data


@_learner_read
def topic_terms(request, topic_id):
    pk = _published_topic_id(topic_id)
    translations = list(
        TermTranslation.objects.select_related("term")
        .filter(term__topic_id=pk, term__topic__status=TopicStatus.PUBLISHED, language=language_from_query(request.GET))
        .order_by("term__position", "term_id")
    )
    if not translations:  # Every Published topic has a bilingual glossary.
        raise Http404
    return TermSerializer(translations, many=True).data


@_learner_read
def topic_interviewer_questions(request, topic_id):
    pk = _published_topic_id(topic_id)
    language = language_from_query(request.GET)
    translation = _topic_translations(language).filter(topic_id=pk).first()
    if translation is None:
        raise Http404
    questions = InterviewerQuestionTranslation.objects.select_related("question").filter(
        question__topic_id=pk, question__topic__status=TopicStatus.PUBLISHED, language=language,
    ).order_by("question__position", "question_id")
    return InterviewerQuestionsSerializer({
        "topic_id": pk, "title": translation.title, "language": language, "questions": questions,
    }).data
