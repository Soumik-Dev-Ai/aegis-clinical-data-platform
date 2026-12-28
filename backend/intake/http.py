import json
import time
from functools import wraps

from django.core.exceptions import RequestDataTooBig
from django.db import connection, transaction
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods


class APIError(Exception):
    def __init__(self, status, reason):
        self.status = status
        self.reason = reason


def private_responses(get_response):
    def handle(request):
        response = get_response(request)
        # Renew active sessions at most once per minute, never on static file requests.
        if request.path.startswith("/api/") and request.user.is_authenticated and response.status_code < 400:
            now = int(time.time())
            if now - request.session.get("renewed_at", 0) >= 60:
                request.session["renewed_at"] = now
        response["Cache-Control"] = "private, no-store"
        return response
    return handle


def bind_workspace(tenant, user_id):
    if connection.vendor == "postgresql":
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT set_config('aegis.workspace', %s, true), set_config('aegis.user', %s, true)",
                [str(tenant), str(user_id) if user_id else ""],
            )


def api(*methods):
    def decorate(view):
        @require_http_methods(methods)
        @wraps(view)
        def handle(request, *args, **kwargs):
            try:
                tenant = kwargs.get("workspace_id")
                if tenant is not None and connection.vendor == "postgresql":
                    with transaction.atomic():
                        bind_workspace(tenant, request.user.pk)
                        return view(request, *args, **kwargs)
                return view(request, *args, **kwargs)
            except APIError as exc:
                return JsonResponse({"error": exc.reason}, status=exc.status)
            except RequestDataTooBig:
                return JsonResponse({"error": "body_size"}, status=413)
        return handle
    return decorate


def _unique_object(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError
    return result


def body(request):
    if request.content_type != "application/json":
        raise APIError(415, "json_required")
    try:
        if int(request.META.get("CONTENT_LENGTH") or 0) > 32_768 or len(request.body) > 32_768:
            raise APIError(413, "body_size")
        value = json.loads(request.body, object_pairs_hook=_unique_object)
        if not isinstance(value, dict):
            raise ValueError
    except (ValueError, UnicodeError, RecursionError) as exc:
        raise APIError(400, "invalid_json") from exc
    return value


def required_text(data, key, maximum):
    value = data.get(key)
    if (not isinstance(value, str) or not value.strip() or len(value) > maximum or
            "\x00" in value or any(0xD800 <= ord(ch) <= 0xDFFF for ch in value)):
        raise APIError(422, f"invalid_{key}")
    return value.strip()
