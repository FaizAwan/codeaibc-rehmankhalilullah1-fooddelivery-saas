from django.contrib.auth import authenticate, login, logout
from django.middleware.csrf import get_token
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_http_methods

from core.models import AuditLog, ContactMessage, Notification, Setting, User
from core.utils import (
    check_login_rate_limit,
    clear_login_failures,
    json_err,
    json_ok,
    log_audit,
    paginate_and_filter,
    parse_json_body,
    record_login_failure,
    require_roles,
)
from tenants.models import Tenant


def _serialize_user(u):
    return {
        "id": u.id,
        "username": u.username,
        "email": u.email,
        "first_name": u.first_name,
        "last_name": u.last_name,
        "role": u.role,
        "phone": u.phone,
        "is_active_role": u.is_active_role,
        "tenant_id": u.tenant_id,
        "tenant_name": u.tenant.name if u.tenant else None,
        "tenant_status": u.tenant.status if u.tenant else None,
    }


@require_http_methods(["GET"])
def health_view(request):
    return json_ok({"status": "ok"})


@ensure_csrf_cookie
@require_http_methods(["GET"])
def auth_me_view(request):
    token = get_token(request)
    if not request.user.is_authenticated:
        return json_ok({"authenticated": False, "csrfToken": token})
    return json_ok(
        {
            "authenticated": True,
            "csrfToken": token,
            "user": _serialize_user(request.user),
        }
    )


@require_http_methods(["POST"])
def auth_login_view(request):
    data = parse_json_body(request)
    if data is None:
        return json_err("Invalid JSON body.")
    username = (data.get("username") or "").strip()
    password = data.get("password") or ""
    if not username or not password:
        return json_err("Username and password are required.")

    if check_login_rate_limit(request, username):
        return json_err("Too many failed login attempts. Try again in 5 minutes.", status=429)

    user = authenticate(request, username=username, password=password)
    if not user:
        record_login_failure(request, username)
        return json_err("Invalid username or password.", status=401)
    if not user.is_active or not user.is_active_role:
        return json_err("Account is disabled.", status=403)

    clear_login_failures(request, username)
    login(request, user)
    if user.tenant:
        log_audit(request, "login", "User", user.id, {"role": user.role}, tenant=user.tenant)

    return json_ok({"user": _serialize_user(user)})


@require_http_methods(["POST"])
def auth_logout_view(request):
    logout(request)
    return json_ok({"ok": True})


@require_http_methods(["POST"])
def register_customer_view(request):
    data = parse_json_body(request)
    if data is None:
        return json_err("Invalid JSON body.")
    tenant_slug = (data.get("tenant_slug") or "").strip()
    username = (data.get("username") or "").strip()
    password = data.get("password") or ""
    email = (data.get("email") or "").strip()
    phone = (data.get("phone") or "").strip()

    if not all([tenant_slug, username, password]):
        return json_err("tenant_slug, username, and password are required.")
    if len(password) < 8:
        return json_err("Password must be at least 8 characters.")

    tenant = Tenant.objects.filter(slug=tenant_slug).first()
    if not tenant:
        return json_err("Business (tenant) not found.", status=404)
    if User.objects.filter(username=username).exists():
        return json_err("Username already taken.")

    user = User.objects.create_user(
        username=username,
        password=password,
        email=email,
        phone=phone,
        role=User.ROLE_CUSTOMER,
        tenant=tenant,
    )
    login(request, user)
    log_audit(request, "create", "User", user.id, {"role": "customer"}, tenant=tenant)
    return json_ok({"user": _serialize_user(user)}, status=201)


# --- Module 21: Users and Roles ---
@require_roles(User.ROLE_ADMIN)
@require_http_methods(["GET", "POST"])
def users_list_create(request):
    if request.method == "GET":
        qs = User.objects.filter(tenant=request.tenant)
        page_obj, meta = paginate_and_filter(
            request,
            qs,
            search_fields=("username", "email", "first_name", "last_name", "phone"),
            filter_fields=("role", "is_active_role"),
            default_sort="-id",
            allowed_sorts=("id", "username", "role"),
        )
        return json_ok({"results": [_serialize_user(u) for u in page_obj.object_list], "meta": meta})

    data = parse_json_body(request)
    if data is None:
        return json_err("Invalid JSON body.")
    username = (data.get("username") or "").strip()
    password = data.get("password") or ""
    role = data.get("role") or User.ROLE_CUSTOMER
    if not username or not password:
        return json_err("username and password are required.")
    if role not in (User.ROLE_ADMIN, User.ROLE_RESTAURANT, User.ROLE_RIDER, User.ROLE_CUSTOMER):
        return json_err("Invalid role.")
    if User.objects.filter(username=username).exists():
        return json_err("Username already exists.")

    u = User.objects.create_user(
        username=username,
        password=password,
        email=(data.get("email") or "").strip(),
        first_name=(data.get("first_name") or "").strip(),
        last_name=(data.get("last_name") or "").strip(),
        phone=(data.get("phone") or "").strip(),
        role=role,
        tenant=request.tenant,
    )
    log_audit(request, "create", "User", u.id, {"role": role})
    return json_ok({"item": _serialize_user(u)}, status=201)


@require_roles(User.ROLE_ADMIN)
@require_http_methods(["GET", "PUT", "PATCH", "DELETE"])
def user_detail(request, pk):
    u = User.objects.filter(id=pk, tenant=request.tenant).first()
    if not u:
        return json_err("User not found.", status=404)
    if request.method == "GET":
        return json_ok({"item": _serialize_user(u)})
    if request.method in ("PUT", "PATCH"):
        data = parse_json_body(request)
        if data is None:
            return json_err("Invalid JSON body.")
        for f in ("email", "first_name", "last_name", "phone"):
            if f in data:
                setattr(u, f, (data[f] or "").strip())
        if "role" in data and data["role"] in (
            User.ROLE_ADMIN,
            User.ROLE_RESTAURANT,
            User.ROLE_RIDER,
            User.ROLE_CUSTOMER,
        ):
            u.role = data["role"]
        if "is_active_role" in data:
            u.is_active_role = bool(data["is_active_role"])
        if data.get("password"):
            u.set_password(data["password"])
        u.save()
        log_audit(request, "update", "User", u.id)
        return json_ok({"item": _serialize_user(u)})

    if u.id == request.user.id:
        return json_err("Cannot delete your own account.")
    u.delete()
    log_audit(request, "delete", "User", pk)
    return json_ok({"deleted": True})


# --- Module 23: Settings ---
@require_roles(User.ROLE_ADMIN)
@require_http_methods(["GET", "POST"])
def settings_list_create(request):
    if request.method == "GET":
        qs = Setting.objects.filter(tenant=request.tenant)
        page_obj, meta = paginate_and_filter(
            request, qs, search_fields=("key", "value", "description"), default_sort="key", allowed_sorts=("id", "key")
        )
        items = [
            {"id": s.id, "key": s.key, "value": s.value, "description": s.description} for s in page_obj.object_list
        ]
        return json_ok({"results": items, "meta": meta})

    data = parse_json_body(request)
    if data is None:
        return json_err("Invalid JSON body.")
    key = (data.get("key") or "").strip()
    if not key:
        return json_err("key is required.")
    s, created = Setting.objects.update_or_create(
        tenant=request.tenant,
        key=key,
        defaults={"value": str(data.get("value", "")), "description": (data.get("description") or "").strip()},
    )
    log_audit(request, "create" if created else "update", "Setting", s.id, {"key": key})
    return json_ok({"item": {"id": s.id, "key": s.key, "value": s.value, "description": s.description}}, status=201 if created else 200)


@require_roles(User.ROLE_ADMIN)
@require_http_methods(["GET", "PUT", "PATCH", "DELETE"])
def setting_detail(request, pk):
    s = Setting.objects.filter(id=pk, tenant=request.tenant).first()
    if not s:
        return json_err("Setting not found.", status=404)
    if request.method == "GET":
        return json_ok({"item": {"id": s.id, "key": s.key, "value": s.value, "description": s.description}})
    if request.method in ("PUT", "PATCH"):
        data = parse_json_body(request)
        if data is None:
            return json_err("Invalid JSON body.")
        if "value" in data:
            s.value = str(data["value"])
        if "description" in data:
            s.description = (data["description"] or "").strip()
        s.save()
        log_audit(request, "update", "Setting", s.id)
        return json_ok({"item": {"id": s.id, "key": s.key, "value": s.value, "description": s.description}})
    s.delete()
    log_audit(request, "delete", "Setting", pk)
    return json_ok({"deleted": True})


# --- Module 24: Notifications ---
@require_roles(User.ROLE_ADMIN, User.ROLE_RESTAURANT, User.ROLE_RIDER, User.ROLE_CUSTOMER)
@require_http_methods(["GET", "POST"])
def notifications_list_create(request):
    if request.method == "GET":
        qs = Notification.objects.filter(tenant=request.tenant, user=request.user)
        page_obj, meta = paginate_and_filter(
            request, qs, search_fields=("title", "message"), filter_fields=("is_read",), default_sort="-created_at"
        )
        items = [
            {
                "id": n.id,
                "title": n.title,
                "message": n.message,
                "is_read": n.is_read,
                "link": n.link,
                "created_at": n.created_at.isoformat(),
            }
            for n in page_obj.object_list
        ]
        return json_ok({"results": items, "meta": meta})

    if request.user.role != User.ROLE_ADMIN:
        return json_err("Only admin can create notifications.", status=403)
    data = parse_json_body(request)
    if data is None:
        return json_err("Invalid JSON body.")
    target_user = User.objects.filter(id=data.get("user_id"), tenant=request.tenant).first()
    if not target_user:
        return json_err("Target user not found.", status=404)
    n = Notification.objects.create(
        tenant=request.tenant,
        user=target_user,
        title=(data.get("title") or "").strip(),
        message=(data.get("message") or "").strip(),
        link=(data.get("link") or "").strip(),
    )
    return json_ok({"item": {"id": n.id, "title": n.title, "message": n.message, "is_read": n.is_read}}, status=201)


@require_roles(User.ROLE_ADMIN, User.ROLE_RESTAURANT, User.ROLE_RIDER, User.ROLE_CUSTOMER)
@require_http_methods(["POST"])
def notification_mark_read(request, pk):
    n = Notification.objects.filter(id=pk, tenant=request.tenant, user=request.user).first()
    if not n:
        return json_err("Notification not found.", status=404)
    n.is_read = True
    n.save(update_fields=["is_read", "updated_at"])
    return json_ok({"item": {"id": n.id, "is_read": n.is_read}})


# --- Module 25: Audit Log (Read-only) ---
@require_roles(User.ROLE_ADMIN)
@require_http_methods(["GET"])
def audit_logs_list(request):
    qs = AuditLog.objects.filter(tenant=request.tenant).select_related("actor")
    page_obj, meta = paginate_and_filter(
        request,
        qs,
        search_fields=("action", "model_name", "object_id"),
        filter_fields=("action", "model_name"),
        default_sort="-created_at",
    )
    items = [
        {
            "id": a.id,
            "actor": a.actor.username if a.actor else "system",
            "action": a.action,
            "model_name": a.model_name,
            "object_id": a.object_id,
            "details": a.details,
            "ip_address": a.ip_address,
            "created_at": a.created_at.isoformat(),
        }
        for a in page_obj.object_list
    ]
    return json_ok({"results": items, "meta": meta})


# --- Module 26: Contact Messages ---
@require_roles(User.ROLE_ADMIN, User.ROLE_CUSTOMER, User.ROLE_RESTAURANT, User.ROLE_RIDER)
@require_http_methods(["GET", "POST"])
def contact_messages_list_create(request):
    if request.method == "GET":
        if request.user.role != User.ROLE_ADMIN:
            qs = ContactMessage.objects.filter(tenant=request.tenant, email=request.user.email)
        else:
            qs = ContactMessage.objects.filter(tenant=request.tenant)
        page_obj, meta = paginate_and_filter(
            request, qs, search_fields=("name", "email", "subject", "message"), filter_fields=("status",)
        )
        items = [
            {
                "id": m.id,
                "name": m.name,
                "email": m.email,
                "subject": m.subject,
                "message": m.message,
                "status": m.status,
                "created_at": m.created_at.isoformat(),
            }
            for m in page_obj.object_list
        ]
        return json_ok({"results": items, "meta": meta})

    data = parse_json_body(request)
    if data is None:
        return json_err("Invalid JSON body.")
    name = (data.get("name") or request.user.username).strip()
    email = (data.get("email") or request.user.email or "user@example.com").strip()
    subject = (data.get("subject") or "").strip()
    message = (data.get("message") or "").strip()
    if not subject or not message:
        return json_err("subject and message are required.")
    m = ContactMessage.objects.create(
        tenant=request.tenant, name=name, email=email, subject=subject, message=message
    )
    log_audit(request, "create", "ContactMessage", m.id)
    return json_ok({"item": {"id": m.id, "subject": m.subject, "status": m.status}}, status=201)


@require_roles(User.ROLE_ADMIN)
@require_http_methods(["GET", "PUT", "PATCH", "DELETE"])
def contact_message_detail(request, pk):
    m = ContactMessage.objects.filter(id=pk, tenant=request.tenant).first()
    if not m:
        return json_err("Contact message not found.", status=404)
    if request.method == "GET":
        return json_ok(
            {
                "item": {
                    "id": m.id,
                    "name": m.name,
                    "email": m.email,
                    "subject": m.subject,
                    "message": m.message,
                    "status": m.status,
                }
            }
        )
    if request.method in ("PUT", "PATCH"):
        data = parse_json_body(request)
        if data is None:
            return json_err("Invalid JSON body.")
        if data.get("status") in (ContactMessage.STATUS_NEW, ContactMessage.STATUS_READ, ContactMessage.STATUS_REPLIED):
            m.status = data["status"]
        m.save()
        log_audit(request, "update", "ContactMessage", m.id)
        return json_ok({"item": {"id": m.id, "status": m.status}})
    m.delete()
    log_audit(request, "delete", "ContactMessage", pk)
    return json_ok({"deleted": True})
