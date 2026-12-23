from decimal import Decimal
from django.db.models import Sum
from django.utils import timezone
from django.views.decorators.http import require_http_methods

from catalog.models import Restaurant
from core.models import User
from core.utils import json_err, json_ok, log_audit, paginate_and_filter, parse_json_body, require_roles
from delivery.models import Rider
from finance.models import Payment, Refund, RestaurantSettlement
from ordering.models import Order


# --- Module 17: Payments ---
@require_roles(User.ROLE_ADMIN, User.ROLE_RESTAURANT, User.ROLE_CUSTOMER)
@require_http_methods(["GET", "POST"])
def payments_list_create(request):
    if request.method == "GET":
        qs = Payment.objects.filter(tenant=request.tenant).select_related("order")
        if request.user.role == User.ROLE_CUSTOMER:
            qs = qs.filter(order__customer__user=request.user)
        page_obj, meta = paginate_and_filter(request, qs, search_fields=("reference_no",), filter_fields=("status", "method"))
        items = [
            {
                "id": p.id,
                "order_id": p.order_id,
                "amount_pkr": str(p.amount_pkr),
                "method": p.method,
                "reference_no": p.reference_no,
                "status": p.status,
                "reverse_reason": p.reverse_reason,
            }
            for p in page_obj.object_list
        ]
        return json_ok({"results": items, "meta": meta})

    data = parse_json_body(request)
    if data is None:
        return json_err("Invalid JSON body.")
    order = Order.objects.filter(id=data.get("order_id"), tenant=request.tenant).first()
    if not order:
        return json_err("Order not found.", status=404)
    p = Payment.objects.create(
        tenant=request.tenant,
        order=order,
        amount_pkr=Decimal(str(data.get("amount_pkr", order.total_pkr))),
        method=data.get("method", Payment.METHOD_COD),
        reference_no=(data.get("reference_no") or "").strip(),
        status=Payment.STATUS_PENDING,
    )
    log_audit(request, "create", "Payment", p.id)
    return json_ok({"item": {"id": p.id, "status": p.status, "amount_pkr": str(p.amount_pkr)}}, status=201)


@require_roles(User.ROLE_ADMIN)
@require_http_methods(["POST"])
def payment_approve(request, pk):
    p = Payment.objects.filter(id=pk, tenant=request.tenant).first()
    if not p:
        return json_err("Payment not found.", status=404)
    p.status = Payment.STATUS_PAID
    p.approved_by = request.user
    p.save()
    log_audit(request, "approve", "Payment", p.id)
    return json_ok({"item": {"id": p.id, "status": p.status}})


@require_roles(User.ROLE_ADMIN)
@require_http_methods(["POST"])
def payment_reverse(request, pk):
    data = parse_json_body(request) or {}
    reason = (data.get("reason") or "").strip()
    if not reason:
        return json_err("Reversal reason is required.")
    p = Payment.objects.filter(id=pk, tenant=request.tenant).first()
    if not p:
        return json_err("Payment not found.", status=404)
    p.status = Payment.STATUS_REVERSED
    p.reversed_by = request.user
    p.reversed_at = timezone.now()
    p.reverse_reason = reason
    p.save()
    log_audit(request, "reverse", "Payment", p.id, {"reason": reason})
    return json_ok({"item": {"id": p.id, "status": p.status, "reverse_reason": p.reverse_reason}})


# --- Module 18: Refunds ---
@require_roles(User.ROLE_ADMIN, User.ROLE_CUSTOMER)
@require_http_methods(["GET", "POST"])
def refunds_list_create(request):
    if request.method == "GET":
        qs = Refund.objects.filter(tenant=request.tenant).select_related("order")
        if request.user.role == User.ROLE_CUSTOMER:
            qs = qs.filter(order__customer__user=request.user)
        page_obj, meta = paginate_and_filter(request, qs, search_fields=("reason",), filter_fields=("status",))
        items = [{"id": r.id, "order_id": r.order_id, "amount_pkr": str(r.amount_pkr), "reason": r.reason, "status": r.status, "reverse_reason": r.reverse_reason} for r in page_obj.object_list]
        return json_ok({"results": items, "meta": meta})

    data = parse_json_body(request)
    if data is None:
        return json_err("Invalid JSON body.")
    order = Order.objects.filter(id=data.get("order_id"), tenant=request.tenant).first()
    if not order:
        return json_err("Order not found.", status=404)
    reason = (data.get("reason") or "").strip()
    if not reason:
        return json_err("Refund reason is required.")
    r = Refund.objects.create(
        tenant=request.tenant,
        order=order,
        amount_pkr=Decimal(str(data.get("amount_pkr", order.total_pkr))),
        reason=reason,
    )
    log_audit(request, "create", "Refund", r.id)
    return json_ok({"item": {"id": r.id, "status": r.status}}, status=201)


@require_roles(User.ROLE_ADMIN)
@require_http_methods(["POST"])
def refund_reverse(request, pk):
    data = parse_json_body(request) or {}
    reason = (data.get("reason") or "").strip()
    if not reason:
        return json_err("Reversal reason is required.")
    r = Refund.objects.filter(id=pk, tenant=request.tenant).first()
    if not r:
        return json_err("Refund not found.", status=404)
    r.status = Refund.STATUS_REVERSED
    r.reversed_by = request.user
    r.reversed_at = timezone.now()
    r.reverse_reason = reason
    r.save()
    log_audit(request, "reverse", "Refund", r.id, {"reason": reason})
    return json_ok({"item": {"id": r.id, "status": r.status}})


# --- Module 19: Restaurant Settlements ---
@require_roles(User.ROLE_ADMIN, User.ROLE_RESTAURANT)
@require_http_methods(["GET", "POST"])
def settlements_list_create(request):
    if request.method == "GET":
        qs = RestaurantSettlement.objects.filter(tenant=request.tenant).select_related("restaurant")
        page_obj, meta = paginate_and_filter(request, qs, search_fields=("period_label", "restaurant__name"), filter_fields=("status", "restaurant_id"))
        items = [{"id": s.id, "restaurant_name": s.restaurant.name, "amount_pkr": str(s.amount_pkr), "period_label": s.period_label, "status": s.status, "reverse_reason": s.reverse_reason} for s in page_obj.object_list]
        return json_ok({"results": items, "meta": meta})

    if request.user.role != User.ROLE_ADMIN:
        return json_err("Only admin can create settlements.", status=403)
    data = parse_json_body(request)
    if data is None:
        return json_err("Invalid JSON body.")
    rest = Restaurant.objects.filter(id=data.get("restaurant_id"), tenant=request.tenant).first()
    if not rest:
        return json_err("Restaurant not found.", status=404)
    s = RestaurantSettlement.objects.create(
        tenant=request.tenant,
        restaurant=rest,
        amount_pkr=Decimal(str(data.get("amount_pkr", 0))),
        period_label=(data.get("period_label") or "Current Period").strip(),
    )
    log_audit(request, "create", "RestaurantSettlement", s.id)
    return json_ok({"item": {"id": s.id, "status": s.status}}, status=201)


@require_roles(User.ROLE_ADMIN)
@require_http_methods(["POST"])
def settlement_reverse(request, pk):
    data = parse_json_body(request) or {}
    reason = (data.get("reason") or "").strip()
    if not reason:
        return json_err("Reversal reason is required.")
    s = RestaurantSettlement.objects.filter(id=pk, tenant=request.tenant).first()
    if not s:
        return json_err("Settlement not found.", status=404)
    s.status = RestaurantSettlement.STATUS_REVERSED
    s.reversed_by = request.user
    s.reversed_at = timezone.now()
    s.reverse_reason = reason
    s.save()
    log_audit(request, "reverse", "RestaurantSettlement", s.id, {"reason": reason})
    return json_ok({"item": {"id": s.id, "status": s.status}})


# --- Dashboard & Printable Reports ---
@require_roles(User.ROLE_ADMIN, User.ROLE_RESTAURANT, User.ROLE_RIDER, User.ROLE_CUSTOMER)
@require_http_methods(["GET"])
def dashboard_summary(request):
    t = request.tenant
    orders_qs = Order.objects.filter(tenant=t)
    revenue = orders_qs.filter(status=Order.STATUS_DELIVERED).aggregate(total=Sum("total_pkr"))["total"] or Decimal("0.00")
    return json_ok(
        {
            "tenant_name": t.name,
            "restaurants_count": Restaurant.objects.filter(tenant=t).count(),
            "riders_count": Rider.objects.filter(tenant=t).count(),
            "orders_total": orders_qs.count(),
            "orders_placed": orders_qs.filter(status=Order.STATUS_PLACED).count(),
            "orders_delivered": orders_qs.filter(status=Order.STATUS_DELIVERED).count(),
            "revenue_pkr": str(revenue),
        }
    )
