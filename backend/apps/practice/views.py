import logging
from functools import wraps

from django.http import Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.views.decorators.cache import never_cache
from rest_framework.exceptions import UnsupportedMediaType, ValidationError

from apps.assessments.models import Attempt, AttemptStatus
from apps.assessments.reading import SectionReadRequired, require_section_read, require_topic_read
from apps.assessments.progress_state import ProgressWriteError, progress_transaction, require_generation
from apps.learning.merged_links import topic_not_found
from apps.learning.models import AssessmentMode, Topic, TopicSection, TopicStatus
from apps.learning.serializers import language_from_query
from config.api import authentication_required, error_response, method_not_allowed, parse_json_payload, pk_from_path

from .checking import ANSWER_MAX_LENGTH, InvalidAnswer, normalize_answer, verdict_for
from .models import PracticeSubmission, PracticeTask, SubmissionStatus
from .serializers import (
    DeletePracticeSerializer, PendingPracticeSerializer, PracticePreviewSerializer,
    StartPracticeSerializer, SubmitPracticeSerializer, SubmittedPracticeSerializer,
)
from .services import build_snapshot


logger = logging.getLogger(__name__)


def practice_endpoint(method):
    def decorate(view):
        @wraps(view)
        @never_cache
        def endpoint(request, *args, **kwargs):
            if request.method != method:
                return method_not_allowed(method)
            try:
                if not request.user.is_authenticated:
                    return authentication_required()
                return view(request, *args, **kwargs)
            except Http404:
                return topic_not_found(method, kwargs.get("topic_id"))
            except UnsupportedMediaType:
                return error_response("unsupported_media_type", "Expected application/json.", 415)
            except ProgressWriteError as exc:
                return error_response(exc.code, exc.message, 409)
            except SectionReadRequired as exc:
                return error_response(exc.code, exc.message, 403)
            except (InvalidAnswer, ValidationError):
                return error_response("validation_error", "Invalid practice request.", 400)
            except Exception as exc:
                logger.error("Practice request failed (%s)", type(exc).__name__)
                return error_response("internal_error", "Practice request could not be completed.", 500)
        return endpoint
    return decorate


def request_data(request, serializer_class):
    if request.GET:
        raise ValidationError("Unexpected query parameters.")
    serializer = serializer_class(data=parse_json_payload(request))
    serializer.is_valid(raise_exception=True)
    return serializer.validated_data


def published_task(topic_id):
    return get_object_or_404(
        PracticeTask.objects.select_related("topic_practice__topic").prefetch_related("translations"),
        topic_practice__topic_id=topic_id, topic_practice__topic__status=TopicStatus.PUBLISHED,
        status=TopicStatus.PUBLISHED, section__isnull=True,
    )


def blocked_by(user_id, topic_id, section=None):
    reasons = []
    try:
        if section is None:
            require_topic_read(user_id, topic_id)
        else:
            require_section_read(user_id, section)
    except SectionReadRequired:
        reasons.append("article_not_read")
    # Section identity survives a course merge. Attempt.topic is the immutable origin.
    scope = {"section": section, "section__topic_id": topic_id} if section is not None else {
        "section__isnull": True, "topic_id": topic_id,
    }
    if not Attempt.objects.filter(user_id=user_id, status=AttemptStatus.SUBMITTED, **scope).exists():
        reasons.append("test_not_submitted")
    return reasons


def owned_submission(request, submission_id, *, lock=False):
    rows = PracticeSubmission.objects.select_for_update() if lock else PracticeSubmission.objects.all()
    return get_object_or_404(rows, pk=pk_from_path(submission_id), user_id=request.user.pk)


@practice_endpoint("GET")
def preview(request, topic_id):
    topic = get_object_or_404(Topic, pk=pk_from_path(topic_id), status=TopicStatus.PUBLISHED)
    if topic.assessment_mode == AssessmentMode.SECTIONED:
        return error_response("section_assessment_required", "Choose a task of a specific section.", 403)
    task = published_task(pk_from_path(topic_id))
    language = language_from_query(request.GET)
    reasons = blocked_by(request.user.pk, task.topic_practice.topic_id)
    payload = {
        "topic_id": str(task.topic_practice.topic_id), "task_id": str(task.pk),
        "practice_kind": task.topic_practice.practice_kind, "language": language,
        "title": next(row.title for row in task.translations.all() if row.language == language),
        "can_start": not reasons, "blocked_by": reasons,
        "normalization_mode": task.normalization_mode, "answer_max_length": ANSWER_MAX_LENGTH,
    }
    return JsonResponse({"data": PracticePreviewSerializer(payload).data})


@practice_endpoint("POST")
@progress_transaction
def start(request, topic_id):
    topic = get_object_or_404(Topic.objects.select_for_update(), pk=pk_from_path(topic_id), status=TopicStatus.PUBLISHED)
    if topic.assessment_mode == AssessmentMode.SECTIONED:
        return error_response("section_assessment_required", "Choose a task of a specific section.", 403)
    task = published_task(topic.pk)
    require_generation(request, request.progress_state)
    data = request_data(request, StartPracticeSerializer)
    require_topic_read(request.user.pk, topic.pk)
    if blocked_by(request.user.pk, topic.pk):
        return error_response("practice_locked", "Read the article and submit a test first.", 403)
    submission = PracticeSubmission.objects.create(user_id=request.user.pk, task=task, task_snapshot=build_snapshot(task, topic))
    return JsonResponse({"data": PendingPracticeSerializer(submission, context={"language": data["language"]}).data}, status=201)


def published_section(topic_id, section_id, *, lock=False):
    topics = Topic.objects.select_for_update() if lock else Topic.objects.all()
    topic = get_object_or_404(topics, pk=pk_from_path(topic_id), status=TopicStatus.PUBLISHED, assessment_mode=AssessmentMode.SECTIONED)
    return get_object_or_404(TopicSection, topic=topic, pk=pk_from_path(section_id), status=TopicStatus.PUBLISHED)


def section_tasks(section):
    return PracticeTask.objects.select_related("topic_practice").prefetch_related("translations").filter(
        topic_practice__topic_id=section.topic_id, section=section, status=TopicStatus.PUBLISHED,
    ).order_by("position", "pk")


def public_task_preview(task, user_id, section, language):
    reasons = blocked_by(user_id, section.topic_id, section)
    return {
        "topic_id": str(section.topic_id), "section_id": str(section.pk), "task_id": str(task.pk),
        "practice_kind": task.topic_practice.practice_kind, "language": language,
        "title": next(row.title for row in task.translations.all() if row.language == language),
        "can_start": not reasons, "blocked_by": reasons,
        "normalization_mode": task.normalization_mode, "answer_max_length": ANSWER_MAX_LENGTH,
    }


@practice_endpoint("GET")
def section_list(request, topic_id, section_id):
    language = language_from_query(request.GET)
    section = published_section(topic_id, section_id)
    tasks = []
    for task in section_tasks(section):
        work = PracticeSubmission.objects.filter(user_id=request.user.pk, task=task)
        status = "passed" if work.filter(verdict="correct").exists() else "failed" if work.filter(status=SubmissionStatus.SUBMITTED).exists() else "unattempted"
        last_id = work.order_by("-pk").values_list("pk", flat=True).first()
        tasks.append({**public_task_preview(task, request.user.pk, section, language), "position": task.position,
            "status": status, "submission_id": str(last_id) if last_id else None})
    return JsonResponse({"data": {"topic_id": str(section.topic_id), "section_id": str(section.pk), "language": language, "tasks": tasks}})


@practice_endpoint("GET")
def section_preview(request, topic_id, section_id, task_id):
    section = published_section(topic_id, section_id)
    task = get_object_or_404(section_tasks(section), pk=pk_from_path(task_id))
    return JsonResponse({"data": public_task_preview(task, request.user.pk, section, language_from_query(request.GET))})


@practice_endpoint("POST")
@progress_transaction
def section_start(request, topic_id, section_id, task_id):
    section = published_section(topic_id, section_id, lock=True)
    task = get_object_or_404(section_tasks(section), pk=pk_from_path(task_id))
    require_generation(request, request.progress_state)
    data = request_data(request, StartPracticeSerializer)
    require_section_read(request.user.pk, section)
    if blocked_by(request.user.pk, section.topic_id, section):
        return error_response("practice_locked", "Submit this section test first.", 403)
    submission = PracticeSubmission.objects.create(user_id=request.user.pk, task=task, task_snapshot=build_snapshot(task, section.topic))
    return JsonResponse({"data": PendingPracticeSerializer(submission, context={"language": data["language"]}).data}, status=201)


@practice_endpoint("GET")
def detail(request, submission_id):
    submission = owned_submission(request, submission_id)
    language = language_from_query(request.GET)
    serializer = (SubmittedPracticeSerializer(submission) if submission.status == SubmissionStatus.SUBMITTED
                  else PendingPracticeSerializer(submission, context={"language": language}))
    return JsonResponse({"data": serializer.data})


@practice_endpoint("POST")
@progress_transaction
def submit(request, submission_id):
    submission = owned_submission(request, submission_id, lock=True)
    require_generation(request, request.progress_state)
    data = request_data(request, SubmitPracticeSerializer)
    normalized = normalize_answer(data["answer_text"], submission.task_snapshot["normalization_mode"])
    if submission.status == SubmissionStatus.SUBMITTED:
        if submission.submitted_answer != normalized or submission.submitted_language != data["language"]:
            return error_response("practice_already_submitted", "This practice submission has already been submitted.", 409)
    else:
        submission.verdict = verdict_for(normalized, submission.task_snapshot["expected_answer"])
        submission.submitted_answer = normalized
        submission.submitted_language = data["language"]
        submission.submitted_at = timezone.now()
        submission.status = SubmissionStatus.SUBMITTED
        submission.save(update_fields=("status", "verdict", "submitted_answer", "submitted_language", "submitted_at"))
    return JsonResponse({"data": SubmittedPracticeSerializer(submission).data})


@practice_endpoint("POST")
@progress_transaction
def delete(request, submission_id):
    submission = owned_submission(request, submission_id, lock=True)
    require_generation(request, request.progress_state)
    request_data(request, DeletePracticeSerializer)
    submission.delete()
    return HttpResponse(status=204)
