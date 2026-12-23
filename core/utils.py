import json
import os
from functools import wraps
from django.core.cache import cache
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import JsonResponse

from core.models import AuditLog


def parse_json_body(request):
    if not request.body:
        return {}
    try:
        return json.loads(request.body.decode("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError):
        return None


def json_ok(data=None, status=200):
    return JsonResponse(data if data is not None else {"ok": True}, status=status)


def json_err(message, status=400, errors=None):
    payload = {"error": message}
    if errors:
        payload["errors"] = errors
    return JsonResponse(payload, status=status)


def get_client_ip(request):
    xff = request.META.get("HTTP_X_FORWARDED_FOR")
    if xff:
        return xff.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR")


def check_login_rate_limit(request, username, max_attempts=5, window_seconds=300):
    ip = get_client_ip(request) or "unknown"
    key = f"login_fail:{ip}:{username.lower()}"
    attempts = cache.get(key, 0)
    return attempts >= max_attempts


def record_login_failure(request, username, window_seconds=300):
    ip = get_client_ip(request) or "unknown"
    key = f"login_fail:{ip}:{username.lower()}"
    attempts = cache.get(key, 0) + 1
    cache.set(key, attempts, window_seconds)


def clear_login_failures(request, username):
    ip = get_client_ip(request) or "unknown"
    key = f"login_fail:{ip}:{username.lower()}"
    cache.delete(key)


def require_roles(*roles):
    """Decorator enforcing authentication, role check, and tenant isolation."""

    def decorator(view_func):
        @wraps(view_func)
        def _wrapped(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return json_err("Authentication required.", status=401)
            if not request.user.is_active_role:
                return json_err("Account role is disabled.", status=403)
            if roles and request.user.role not in roles:
                return json_err("Permission denied for your role.", status=403)
            if request.user.role != "super_admin" and not request.user.tenant_id:
                return json_err("User is not assigned to any tenant.", status=403)
            return view_func(request, *args, **kwargs)

        return _wrapped

    return decorator


def paginate_and_filter(
    request,
    qs,
    search_fields=(),
    filter_fields=(),
    default_sort="-id",
    allowed_sorts=(),
):
    """Applies search (?q=), exact filters, sorting (?sort=), and pagination (?page=&page_size=)."""
    q = (request.GET.get("q") or "").strip()
    if q and search_fields:
        query = Q()
        for field in search_fields:
            query |= Q(**{f"{field}__icontains": q})
        qs = qs.filter(query)

    for field in filter_fields:
        val = request.GET.get(field)
        if val not in (None, ""):
            if val.lower() in ("true", "false"):
                val = val.lower() == "true"
            qs = qs.filter(**{field: val})

    sort = request.GET.get("sort", default_sort)
    if allowed_sorts:
        clean_sort = sort.lstrip("-")
        if clean_sort not in allowed_sorts:
            sort = default_sort
    if sort:
        qs = qs.order_by(sort)

    try:
        page_num = max(1, int(request.GET.get("page", 1)))
    except ValueError:
        page_num = 1
    try:
        page_size = min(100, max(1, int(request.GET.get("page_size", 20))))
    except ValueError:
        page_size = 20

    paginator = Paginator(qs, page_size)
    page_obj = paginator.get_page(page_num)
    return page_obj, {
        "page": page_obj.number,
        "page_size": page_size,
        "total": paginator.count,
        "total_pages": paginator.num_pages,
    }


def log_audit(request, action, model_name, object_id="", details=None, tenant=None):
    t = tenant or getattr(request, "tenant", None)
    if not t:
        return None
    actor = request.user if getattr(request, "user", None) and request.user.is_authenticated else None
    return AuditLog.objects.create(
        tenant=t,
        actor=actor,
        action=action,
        model_name=model_name,
        object_id=str(object_id),
        details=details or {},
        ip_address=get_client_ip(request),
    )


ALLOWED_IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp"}
MAX_IMAGE_BYTES = 2 * 1024 * 1024  # 2 MB


def validate_image_upload(uploaded_file):
    if not uploaded_file:
        return None
    ext = os.path.splitext(uploaded_file.name)[1].lower()
    if ext not in ALLOWED_IMAGE_EXTS:
        return "Invalid file type. Allowed: .jpg, .jpeg, .png, .webp"
    if uploaded_file.size > MAX_IMAGE_BYTES:
        return "File too large. Maximum size is 2 MB."
    return None
