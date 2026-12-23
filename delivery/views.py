from decimal import Decimal
from django.views.decorators.http import require_http_methods

from core.models import User
from core.utils import json_err, json_ok, log_audit, paginate_and_filter, parse_json_body, require_roles
from delivery.models import LiveTracking, Rider, RiderAssignment
from ordering.models import Order


# --- Module 13: Riders ---
@require_roles(User.ROLE_ADMIN, User.ROLE_RESTAURANT, User.ROLE_RIDER)
@require_http_methods(["GET", "POST"])
def riders_list_create(request):
    if request.method == "GET":
        qs = Rider.objects.filter(tenant=request.tenant).select_related("user")
        if request.user.role == User.ROLE_RIDER:
            qs = qs.filter(user=request.user)
        page_obj, meta = paginate_and_filter(
            request, qs, search_fields=("full_name", "phone", "vehicle_number"), filter_fields=("is_available",)
        )
        items = [
            {
                "id": r.id,
                "user_id": r.user_id,
                "full_name": r.full_name,
                "phone": r.phone,
                "vehicle_type": r.vehicle_type,
                "vehicle_number": r.vehicle_number,
                "is_available": r.is_available,
            }
            for r in page_obj.object_list
        ]
        return json_ok({"results": items, "meta": meta})

    if request.user.role != User.ROLE_ADMIN:
        return json_err("Only admin can create riders.", status=403)
    data = parse_json_body(request)
    if data is None:
        return json_err("Invalid JSON body.")
    user = User.objects.filter(id=data.get("user_id"), tenant=request.tenant, role=User.ROLE_RIDER).first()
    if not user:
        return json_err("Rider user not found.", status=404)
    r, _ = Rider.objects.update_or_create(
        tenant=request.tenant,
        user=user,
        defaults={
            "full_name": (data.get("full_name") or user.username).strip(),
            "phone": (data.get("phone") or user.phone).strip(),
            "vehicle_type": (data.get("vehicle_type") or "Bike").strip(),
            "vehicle_number": (data.get("vehicle_number") or "").strip(),
            "is_available": bool(data.get("is_available", True)),
        },
    )
    log_audit(request, "create", "Rider", r.id)
    return json_ok({"item": {"id": r.id, "full_name": r.full_name, "is_available": r.is_available}}, status=201)


@require_roles(User.ROLE_ADMIN, User.ROLE_RIDER)
@require_http_methods(["GET", "PUT", "PATCH", "DELETE"])
def rider_detail(request, pk):
    qs = Rider.objects.filter(id=pk, tenant=request.tenant)
    if request.user.role == User.ROLE_RIDER:
        qs = qs.filter(user=request.user)
    r = qs.first()
    if not r:
        return json_err("Rider not found.", status=404)
    if request.method == "GET":
        return json_ok({"item": {"id": r.id, "full_name": r.full_name, "phone": r.phone, "vehicle_type": r.vehicle_type, "vehicle_number": r.vehicle_number, "is_available": r.is_available}})
    if request.method in ("PUT", "PATCH"):
        data = parse_json_body(request) or {}
        for f in ("full_name", "phone", "vehicle_type", "vehicle_number"):
            if f in data:
                setattr(r, f, (data[f] or "").strip())
        if "is_available" in data:
            r.is_available = bool(data["is_available"])
        r.save()
        return json_ok({"item": {"id": r.id, "full_name": r.full_name, "is_available": r.is_available}})
    if request.user.role != User.ROLE_ADMIN:
        return json_err("Permission denied.", status=403)
    r.delete()
    return json_ok({"deleted": True})


# --- Module 14: Rider Assignment ---
@require_roles(User.ROLE_ADMIN, User.ROLE_RESTAURANT, User.ROLE_RIDER)
@require_http_methods(["GET", "POST"])
def rider_assignments_list_create(request):
    if request.method == "GET":
        qs = RiderAssignment.objects.filter(tenant=request.tenant).select_related("order", "rider")
        if request.user.role == User.ROLE_RIDER:
            qs = qs.filter(rider__user=request.user)
        page_obj, meta = paginate_and_filter(request, qs, filter_fields=("status", "rider_id"))
        items = [
            {
                "id": a.id,
                "order_id": a.order_id,
                "order_status": a.order.status,
                "rider_id": a.rider_id,
                "rider_name": a.rider.full_name,
                "status": a.status,
            }
            for a in page_obj.object_list
        ]
        return json_ok({"results": items, "meta": meta})

    if request.user.role not in (User.ROLE_ADMIN, User.ROLE_RESTAURANT):
        return json_err("Permission denied.", status=403)
    data = parse_json_body(request)
    if data is None:
        return json_err("Invalid JSON body.")
    order = Order.objects.filter(id=data.get("order_id"), tenant=request.tenant).first()
    rider = Rider.objects.filter(id=data.get("rider_id"), tenant=request.tenant).first()
    if not order or not rider:
        return json_err("Order or Rider not found.", status=404)
    a, _ = RiderAssignment.objects.update_or_create(
        tenant=request.tenant, order=order, defaults={"rider": rider, "status": RiderAssignment.STATUS_ASSIGNED}
    )
    log_audit(request, "create", "RiderAssignment", a.id, {"order_id": order.id, "rider_id": rider.id})
    return json_ok({"item": {"id": a.id, "order_id": order.id, "rider_id": rider.id, "status": a.status}}, status=201)


# --- Module 15: Live Tracking ---
@require_roles(User.ROLE_ADMIN, User.ROLE_RESTAURANT, User.ROLE_RIDER, User.ROLE_CUSTOMER)
@require_http_methods(["GET", "POST"])
def live_tracking_list_create(request):
    if request.method == "GET":
        qs = LiveTracking.objects.filter(tenant=request.tenant).select_related("order", "rider")
        if request.user.role == User.ROLE_CUSTOMER:
            qs = qs.filter(order__customer__user=request.user)
        page_obj, meta = paginate_and_filter(request, qs, filter_fields=("order_id", "rider_id"), default_sort="-created_at")
        items = [
            {
                "id": t.id,
                "order_id": t.order_id,
                "rider_name": t.rider.full_name,
                "latitude": str(t.latitude),
                "longitude": str(t.longitude),
                "status_note": t.status_note,
                "created_at": t.created_at.isoformat(),
            }
            for t in page_obj.object_list
        ]
        return json_ok({"results": items, "meta": meta})

    if request.user.role not in (User.ROLE_ADMIN, User.ROLE_RIDER):
        return json_err("Only riders or admin can post tracking updates.", status=403)
    data = parse_json_body(request)
    if data is None:
        return json_err("Invalid JSON body.")
    order = Order.objects.filter(id=data.get("order_id"), tenant=request.tenant).first()
    if not order:
        return json_err("Order not found.", status=404)
    rider = Rider.objects.filter(tenant=request.tenant, user=request.user).first()
    if not rider and data.get("rider_id"):
        rider = Rider.objects.filter(id=data["rider_id"], tenant=request.tenant).first()
    if not rider:
        return json_err("Rider profile not found.", status=404)
    t = LiveTracking.objects.create(
        tenant=request.tenant,
        order=order,
        rider=rider,
        latitude=Decimal(str(data.get("latitude", "31.5204"))),
        longitude=Decimal(str(data.get("longitude", "74.3587"))),
        status_note=(data.get("status_note") or "").strip(),
    )
    return json_ok({"item": {"id": t.id, "order_id": order.id, "latitude": str(t.latitude), "longitude": str(t.longitude)}}, status=201)
