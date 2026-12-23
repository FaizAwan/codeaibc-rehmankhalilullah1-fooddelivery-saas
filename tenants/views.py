import os
from datetime import timedelta
from django.contrib.auth import login
from django.db import transaction
from django.utils import timezone
from django.utils.text import slugify
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

from core.models import User
from core.utils import json_err, json_ok, paginate_and_filter, parse_json_body, require_roles
from tenants.models import Plan, Subscription, SubscriptionPayment, Tenant


# --- Module 28: Plans ---
@require_http_methods(["GET", "POST"])
def plans_list_create(request):
    if request.method == "GET":
        qs = Plan.objects.all()
        if not (request.user.is_authenticated and request.user.role == User.ROLE_SUPER_ADMIN):
            qs = qs.filter(is_active=True)
        page_obj, meta = paginate_and_filter(
            request, qs, search_fields=("name", "description"), filter_fields=("is_active",), default_sort="price_pkr"
        )
        items = [
            {
                "id": p.id,
                "name": p.name,
                "price_pkr": str(p.price_pkr),
                "duration_days": p.duration_days,
                "description": p.description,
                "is_active": p.is_active,
            }
            for p in page_obj.object_list
        ]
        return json_ok({"results": items, "meta": meta})

    if not request.user.is_authenticated or request.user.role != User.ROLE_SUPER_ADMIN:
        return json_err("Super Admin required.", status=403)
    data = parse_json_body(request)
    if data is None:
        return json_err("Invalid JSON body.")
    name = (data.get("name") or "").strip()
    if not name:
        return json_err("Plan name is required.")
    p = Plan.objects.create(
        name=name,
        price_pkr=data.get("price_pkr", 6000),
        duration_days=int(data.get("duration_days", 30)),
        description=(data.get("description") or "").strip(),
        is_active=bool(data.get("is_active", True)),
    )
    return json_ok({"item": {"id": p.id, "name": p.name, "price_pkr": str(p.price_pkr)}}, status=201)


@require_roles(User.ROLE_SUPER_ADMIN)
@require_http_methods(["GET", "PUT", "PATCH", "DELETE"])
def plan_detail(request, pk):
    p = Plan.objects.filter(id=pk).first()
    if not p:
        return json_err("Plan not found.", status=404)
    if request.method == "GET":
        return json_ok(
            {
                "item": {
                    "id": p.id,
                    "name": p.name,
                    "price_pkr": str(p.price_pkr),
                    "duration_days": p.duration_days,
                    "description": p.description,
                    "is_active": p.is_active,
                }
            }
        )
    if request.method in ("PUT", "PATCH"):
        data = parse_json_body(request)
        if data is None:
            return json_err("Invalid JSON body.")
        for f in ("name", "description"):
            if f in data:
                setattr(p, f, (data[f] or "").strip())
        if "price_pkr" in data:
            p.price_pkr = data["price_pkr"]
        if "duration_days" in data:
            p.duration_days = int(data["duration_days"])
        if "is_active" in data:
            p.is_active = bool(data["is_active"])
        p.save()
        return json_ok({"item": {"id": p.id, "name": p.name, "price_pkr": str(p.price_pkr)}})
    p.delete()
    return json_ok({"deleted": True})


# --- Module 27: Tenants ---
@require_http_methods(["POST"])
def tenant_signup_view(request):
    data = parse_json_body(request)
    if data is None:
        return json_err("Invalid JSON body.")
    business_name = (data.get("business_name") or "").strip()
    username = (data.get("username") or "").strip()
    password = data.get("password") or ""
    email = (data.get("email") or "").strip()
    phone = (data.get("phone") or "").strip()

    if not all([business_name, username, password, email]):
        return json_err("business_name, username, password, and email are required.")
    if len(password) < 8:
        return json_err("Password must be at least 8 characters.")
    if User.objects.filter(username=username).exists():
        return json_err("Username already taken.")

    base_slug = slugify(business_name) or "tenant"
    slug = base_slug
    idx = 1
    while Tenant.objects.filter(slug=slug).exists():
        slug = f"{base_slug}-{idx}"
        idx += 1

    with transaction.atomic():
        plan, _ = Plan.objects.get_or_create(
            name="Standard Monthly",
            defaults={"price_pkr": 6000, "duration_days": 30, "description": "PKR 6,000/month SaaS plan"},
        )
        tenant = Tenant.objects.create(
            name=business_name,
            slug=slug,
            owner_email=email,
            phone=phone,
            status=Tenant.STATUS_PENDING,
        )
        user = User.objects.create_user(
            username=username,
            password=password,
            email=email,
            phone=phone,
            role=User.ROLE_ADMIN,
            tenant=tenant,
        )
        sub = Subscription.objects.create(tenant=tenant, plan=plan, status=Subscription.STATUS_PENDING)
        login(request, user)

    return json_ok(
        {
            "tenant": {"id": tenant.id, "name": tenant.name, "slug": tenant.slug, "status": tenant.status},
            "subscription_id": sub.id,
        },
        status=201,
    )


@require_roles(User.ROLE_SUPER_ADMIN)
@require_http_methods(["GET", "POST"])
def tenants_list_create(request):
    if request.method == "GET":
        qs = Tenant.objects.all()
        page_obj, meta = paginate_and_filter(
            request, qs, search_fields=("name", "slug", "owner_email"), filter_fields=("status",), default_sort="-created_at"
        )
        items = [
            {
                "id": t.id,
                "name": t.name,
                "slug": t.slug,
                "owner_email": t.owner_email,
                "phone": t.phone,
                "status": t.status,
                "subscription_expires_at": t.subscription_expires_at.isoformat() if t.subscription_expires_at else None,
            }
            for t in page_obj.object_list
        ]
        return json_ok({"results": items, "meta": meta})

    data = parse_json_body(request)
    if data is None:
        return json_err("Invalid JSON body.")
    name = (data.get("name") or "").strip()
    owner_email = (data.get("owner_email") or "").strip()
    if not name or not owner_email:
        return json_err("name and owner_email are required.")
    slug = slugify(data.get("slug") or name)
    if Tenant.objects.filter(slug=slug).exists():
        return json_err("Slug already exists.")
    t = Tenant.objects.create(
        name=name,
        slug=slug,
        owner_email=owner_email,
        phone=(data.get("phone") or "").strip(),
        status=data.get("status", Tenant.STATUS_PENDING),
    )
    return json_ok({"item": {"id": t.id, "name": t.name, "slug": t.slug, "status": t.status}}, status=201)


@require_roles(User.ROLE_SUPER_ADMIN)
@require_http_methods(["GET", "PUT", "PATCH", "DELETE"])
def tenant_detail(request, pk):
    t = Tenant.objects.filter(id=pk).first()
    if not t:
        return json_err("Tenant not found.", status=404)
    if request.method == "GET":
        return json_ok(
            {
                "item": {
                    "id": t.id,
                    "name": t.name,
                    "slug": t.slug,
                    "owner_email": t.owner_email,
                    "phone": t.phone,
                    "status": t.status,
                    "subscription_expires_at": t.subscription_expires_at.isoformat() if t.subscription_expires_at else None,
                }
            }
        )
    if request.method in ("PUT", "PATCH"):
        data = parse_json_body(request)
        if data is None:
            return json_err("Invalid JSON body.")
        for f in ("name", "owner_email", "phone"):
            if f in data:
                setattr(t, f, (data[f] or "").strip())
        if data.get("status") in (Tenant.STATUS_PENDING, Tenant.STATUS_ACTIVE, Tenant.STATUS_EXPIRED, Tenant.STATUS_SUSPENDED):
            t.status = data["status"]
        t.save()
        return json_ok({"item": {"id": t.id, "name": t.name, "status": t.status}})
    t.delete()
    return json_ok({"deleted": True})


# --- Module 29: Subscriptions (No hard delete; use cancel) ---
@require_roles(User.ROLE_SUPER_ADMIN, User.ROLE_ADMIN)
@require_http_methods(["GET"])
def subscriptions_list(request):
    qs = Subscription.objects.select_related("tenant", "plan")
    if request.user.role != User.ROLE_SUPER_ADMIN:
        qs = qs.filter(tenant=request.tenant)
    page_obj, meta = paginate_and_filter(
        request, qs, search_fields=("tenant__name", "plan__name"), filter_fields=("status",), default_sort="-created_at"
    )
    items = [
        {
            "id": s.id,
            "tenant_id": s.tenant_id,
            "tenant_name": s.tenant.name,
            "plan_name": s.plan.name,
            "price_pkr": str(s.plan.price_pkr),
            "status": s.status,
            "starts_at": s.starts_at.isoformat() if s.starts_at else None,
            "ends_at": s.ends_at.isoformat() if s.ends_at else None,
            "cancel_reason": s.cancel_reason,
        }
        for s in page_obj.object_list
    ]
    return json_ok({"results": items, "meta": meta})


@require_roles(User.ROLE_SUPER_ADMIN, User.ROLE_ADMIN)
@require_http_methods(["POST"])
def subscription_cancel(request, pk):
    qs = Subscription.objects.all()
    if request.user.role != User.ROLE_SUPER_ADMIN:
        qs = qs.filter(tenant=request.tenant)
    sub = qs.filter(id=pk).first()
    if not sub:
        return json_err("Subscription not found.", status=404)
    if sub.status == Subscription.STATUS_CANCELLED:
        return json_err("Subscription is already cancelled.")
    data = parse_json_body(request) or {}
    reason = (data.get("reason") or "Cancelled by user").strip()
    sub.status = Subscription.STATUS_CANCELLED
    sub.cancelled_at = timezone.now()
    sub.cancelled_by = request.user
    sub.cancel_reason = reason
    sub.save()
    return json_ok({"item": {"id": sub.id, "status": sub.status, "cancel_reason": sub.cancel_reason}})


# --- Module 30: Subscription Payments (No hard delete; use reverse) ---
def _activate_subscription_payment(payment, approved_by=None, via_callback=False):
    now = timezone.now()
    payment.status = SubscriptionPayment.STATUS_PAID
    payment.verified_by_callback = via_callback
    payment.approved_by = approved_by
    payment.approved_at = now
    payment.save()

    sub = payment.subscription
    sub.status = Subscription.STATUS_ACTIVE
    sub.starts_at = now
    sub.ends_at = now + timedelta(days=sub.plan.duration_days)
    sub.save()

    tenant = payment.tenant
    tenant.status = Tenant.STATUS_ACTIVE
    tenant.subscription_expires_at = sub.ends_at
    tenant.save()


@require_roles(User.ROLE_SUPER_ADMIN, User.ROLE_ADMIN)
@require_http_methods(["GET", "POST"])
def subscription_payments_list_create(request):
    if request.method == "GET":
        qs = SubscriptionPayment.objects.select_related("tenant", "subscription__plan")
        if request.user.role != User.ROLE_SUPER_ADMIN:
            qs = qs.filter(tenant=request.tenant)
        page_obj, meta = paginate_and_filter(
            request, qs, search_fields=("tenant__name", "reference_no"), filter_fields=("status", "method"), default_sort="-created_at"
        )
        items = [
            {
                "id": p.id,
                "tenant_id": p.tenant_id,
                "tenant_name": p.tenant.name,
                "subscription_id": p.subscription_id,
                "amount_pkr": str(p.amount_pkr),
                "method": p.method,
                "reference_no": p.reference_no,
                "status": p.status,
                "verified_by_callback": p.verified_by_callback,
                "approved_at": p.approved_at.isoformat() if p.approved_at else None,
                "reverse_reason": p.reverse_reason,
                "created_at": p.created_at.isoformat(),
            }
            for p in page_obj.object_list
        ]
        return json_ok({"results": items, "meta": meta})

    data = parse_json_body(request)
    if data is None:
        return json_err("Invalid JSON body.")
    method = data.get("method")
    if method not in (
        SubscriptionPayment.METHOD_JAZZCASH,
        SubscriptionPayment.METHOD_EASYPAISA,
        SubscriptionPayment.METHOD_CARD,
        SubscriptionPayment.METHOD_BANK,
    ):
        return json_err("Invalid payment method.")
    sub = Subscription.objects.filter(tenant=request.tenant).order_by("-created_at").first()
    if not sub:
        return json_err("No subscription found for tenant.", status=404)
    p = SubscriptionPayment.objects.create(
        tenant=request.tenant,
        subscription=sub,
        amount_pkr=sub.plan.price_pkr,
        method=method,
        reference_no=(data.get("reference_no") or "").strip(),
        status=SubscriptionPayment.STATUS_PENDING,
    )
    return json_ok({"item": {"id": p.id, "status": p.status, "amount_pkr": str(p.amount_pkr)}}, status=201)


@require_roles(User.ROLE_SUPER_ADMIN)
@require_http_methods(["POST"])
def subscription_payment_approve(request, pk):
    with transaction.atomic():
        p = SubscriptionPayment.objects.select_for_update().filter(id=pk).first()
        if not p:
            return json_err("Payment not found.", status=404)
        if p.status == SubscriptionPayment.STATUS_PAID:
            return json_err("Payment is already marked paid.")
        _activate_subscription_payment(p, approved_by=request.user, via_callback=False)
    return json_ok({"item": {"id": p.id, "status": p.status, "tenant_status": p.tenant.status}})


@require_roles(User.ROLE_SUPER_ADMIN)
@require_http_methods(["POST"])
def subscription_payment_reverse(request, pk):
    data = parse_json_body(request) or {}
    reason = (data.get("reason") or "").strip()
    if not reason:
        return json_err("Reversal reason is required.")
    with transaction.atomic():
        p = SubscriptionPayment.objects.select_for_update().filter(id=pk).first()
        if not p:
            return json_err("Payment not found.", status=404)
        if p.status == SubscriptionPayment.STATUS_REVERSED:
            return json_err("Payment is already reversed.")
        p.status = SubscriptionPayment.STATUS_REVERSED
        p.reversed_by = request.user
        p.reversed_at = timezone.now()
        p.reverse_reason = reason
        p.save()
    return json_ok({"item": {"id": p.id, "status": p.status, "reverse_reason": p.reverse_reason}})


@csrf_exempt
@require_http_methods(["POST"])
def subscription_payment_callback(request):
    """Verified provider callback (JazzCash/EasyPaisa/Card). Never marks paid without valid secret."""
    data = parse_json_body(request)
    if data is None:
        return json_err("Invalid JSON body.")
    secret = request.headers.get("X-Provider-Secret") or data.get("secret")
    expected = os.environ.get("STRIPE_WEBHOOK_SECRET") or os.environ.get("JAZZCASH_INTEGRITY_SALT")
    if not expected or secret != expected:
        return json_err("Invalid or unconfigured provider callback signature.", status=403)

    payment_id = data.get("payment_id")
    with transaction.atomic():
        p = SubscriptionPayment.objects.select_for_update().filter(id=payment_id).first()
        if not p:
            return json_err("Payment not found.", status=404)
        _activate_subscription_payment(p, approved_by=None, via_callback=True)
    return json_ok({"ok": True, "status": p.status})
