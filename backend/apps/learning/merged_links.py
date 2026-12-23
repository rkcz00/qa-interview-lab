"""Only authenticated failed topic GETs can suggest a replacement learner URL."""
from config.api import error_response
from .models import Topic


def topic_not_found(method, topic_id):
    response = error_response("not_found", "Requested resource not found.", 404)
    if method != "GET" or not topic_id or not topic_id.isascii() or not topic_id.isdecimal():
        return response
    if len(topic_id) > 19 or topic_id.startswith("0") or int(topic_id) >= 2**63:
        return response
    if Topic.objects.filter(pk=topic_id, status="draft", curriculum_code="PYTHON2_MERGED").exists():
        target = Topic.objects.filter(status="published", curriculum_code="PYTHON_CORE").first()
        if target:
            response["X-QIL-Canonical-Topic"] = str(target.pk)
    return response
