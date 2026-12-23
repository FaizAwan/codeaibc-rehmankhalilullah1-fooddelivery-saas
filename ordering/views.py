from decimal import Decimal
from django.db import transaction
from django.utils import timezone
from django.views.decorators.http import require_http_methods

from catalog.models import MenuItem, Restaurant
from core.models import Notification, User
from core.utils import json_err, json_ok, log_audit, paginate_and_filter, parse_json_body, require_roles
from ordering.models import Address, Cart, CartItem, Coupon, Customer, KitchenQueue, Order, OrderItem, Review


def _get_or_create_customer(user, tenant):
    cust, _ = Customer.objects.get_or_create(
        tenant=tenant, user=user, defaults={"full_name": user.get_full_name() or user.username, "phone": user.phone}
    )
    return cust


# --- Module 8: Customers ---
@require_roles(User.ROLE_ADMIN, User.ROLE_CUSTOMER)
@require_http_methods(["GET", "POST"])
def customers_list_create(request):
    if request.method == "GET":
        qs = Customer.objects.filter(tenant=request.tenant).select_related("user")
        if request.user.role == User.ROLE_CUSTOMER:
            qs = qs.filter(user=request.user)
        page_obj, meta = paginate_and_filter(request, qs, search_fields=("full_name", "phone", "user__username"))
        items = [{"id": c.id, "user_id": c.user_id, "username": c.user.username, "full_name": c.full_name, "phone": c.phone} for c in page_obj.object_list]
        return json_ok({"results": items, "meta": meta})

    data = parse_json_body(request)
    if data is None:
        return json_err("Invalid JSON body.")
    c = _get_or_create_customer(request.user, request.tenant)
    c.full_name = (data.get("full_name") or c.full_name).strip()
    c.phone = (data.get("phone") or c.phone).strip()
    c.save()
    return json_ok({"item": {"id": c.id, "full_name": c.full_name, "phone": c.phone}}, status=201)


@require_roles(User.ROLE_ADMIN, User.ROLE_CUSTOMER)
@require_http_methods(["GET", "PUT", "PATCH", "DELETE"])
def customer_detail(request, pk):
    qs = Customer.objects.filter(id=pk, tenant=request.tenant)
    if request.user.role == User.ROLE_CUSTOMER:
        qs = qs.filter(user=request.user)
    c = qs.first()
    if not c:
        return json_err("Customer not found.", status=404)
    if request.method == "GET":
        return json_ok({"item": {"id": c.id, "full_name": c.full_name, "phone": c.phone}})
    if request.method in ("PUT", "PATCH"):
        data = parse_json_body(request) or {}
        if "full_name" in data:
            c.full_name = (data["full_name"] or "").strip()
        if "phone" in data:
            c.phone = (data["phone"] or "").strip()
        c.save()
        return json_ok({"item": {"id": c.id, "full_name": c.full_name, "phone": c.phone}})
    if request.user.role != User.ROLE_ADMIN:
        return json_err("Permission denied.", status=403)
    c.delete()
    return json_ok({"deleted": True})


# --- Module 9: Addresses ---
@require_roles(User.ROLE_ADMIN, User.ROLE_CUSTOMER)
@require_http_methods(["GET", "POST"])
def addresses_list_create(request):
    if request.method == "GET":
        qs = Address.objects.filter(tenant=request.tenant).select_related("customer")
        if request.user.role == User.ROLE_CUSTOMER:
            qs = qs.filter(customer__user=request.user)
        page_obj, meta = paginate_and_filter(request, qs, search_fields=("label", "street", "city"))
        items = [{"id": a.id, "customer_id": a.customer_id, "label": a.label, "street": a.street, "city": a.city, "is_default": a.is_default} for a in page_obj.object_list]
        return json_ok({"results": items, "meta": meta})

    data = parse_json_body(request)
    if data is None:
        return json_err("Invalid JSON body.")
    cust = _get_or_create_customer(request.user, request.tenant)
    street = (data.get("street") or "").strip()
    if not street:
        return json_err("street is required.")
    a = Address.objects.create(
        tenant=request.tenant,
        customer=cust,
        label=(data.get("label") or "Home").strip(),
        street=street,
        city=(data.get("city") or "Lahore").strip(),
        is_default=bool(data.get("is_default", False)),
    )
    return json_ok({"item": {"id": a.id, "label": a.label, "street": a.street, "city": a.city}}, status=201)


@require_roles(User.ROLE_ADMIN, User.ROLE_CUSTOMER)
@require_http_methods(["GET", "PUT", "PATCH", "DELETE"])
def address_detail(request, pk):
    qs = Address.objects.filter(id=pk, tenant=request.tenant)
    if request.user.role == User.ROLE_CUSTOMER:
        qs = qs.filter(customer__user=request.user)
    a = qs.first()
    if not a:
        return json_err("Address not found.", status=404)
    if request.method == "GET":
        return json_ok({"item": {"id": a.id, "label": a.label, "street": a.street, "city": a.city, "is_default": a.is_default}})
    if request.method in ("PUT", "PATCH"):
        data = parse_json_body(request) or {}
        for f in ("label", "street", "city"):
            if f in data:
                setattr(a, f, (data[f] or "").strip())
        if "is_default" in data:
            a.is_default = bool(data["is_default"])
        a.save()
        return json_ok({"item": {"id": a.id, "label": a.label, "street": a.street}})
    a.delete()
    return json_ok({"deleted": True})


# --- Module 16: Coupons ---
@require_roles(User.ROLE_ADMIN, User.ROLE_RESTAURANT, User.ROLE_CUSTOMER)
@require_http_methods(["GET", "POST"])
def coupons_list_create(request):
    if request.method == "GET":
        qs = Coupon.objects.filter(tenant=request.tenant)
        page_obj, meta = paginate_and_filter(request, qs, search_fields=("code",), filter_fields=("is_active",))
        items = [{"id": c.id, "code": c.code, "discount_percent": c.discount_percent, "max_discount_pkr": str(c.max_discount_pkr), "is_active": c.is_active} for c in page_obj.object_list]
        return json_ok({"results": items, "meta": meta})

    if request.user.role not in (User.ROLE_ADMIN, User.ROLE_RESTAURANT):
        return json_err("Permission denied.", status=403)
    data = parse_json_body(request)
    if data is None:
        return json_err("Invalid JSON body.")
    code = (data.get("code") or "").strip().upper()
    pct = int(data.get("discount_percent", 10))
    if not code or pct < 1 or pct > 100:
        return json_err("Valid code and discount_percent (1..100) required.")
    c = Coupon.objects.create(
        tenant=request.tenant,
        code=code,
        discount_percent=pct,
        max_discount_pkr=Decimal(str(data.get("max_discount_pkr", 500))),
    )
    log_audit(request, "create", "Coupon", c.id)
    return json_ok({"item": {"id": c.id, "code": c.code, "discount_percent": c.discount_percent}}, status=201)


@require_roles(User.ROLE_ADMIN, User.ROLE_RESTAURANT)
@require_http_methods(["GET", "PUT", "PATCH", "DELETE"])
def coupon_detail(request, pk):
    c = Coupon.objects.filter(id=pk, tenant=request.tenant).first()
    if not c:
        return json_err("Coupon not found.", status=404)
    if request.method == "GET":
        return json_ok({"item": {"id": c.id, "code": c.code, "discount_percent": c.discount_percent, "is_active": c.is_active}})
    if request.method in ("PUT", "PATCH"):
        data = parse_json_body(request) or {}
        if "is_active" in data:
            c.is_active = bool(data["is_active"])
        if "discount_percent" in data:
            c.discount_percent = int(data["discount_percent"])
        c.save()
        return json_ok({"item": {"id": c.id, "code": c.code, "is_active": c.is_active}})
    c.delete()
    return json_ok({"deleted": True})


# --- Module 10: Cart ---
@require_roles(User.ROLE_CUSTOMER, User.ROLE_ADMIN)
@require_http_methods(["GET", "POST", "DELETE"])
def cart_view(request):
    cust = _get_or_create_customer(request.user, request.tenant)
    cart, _ = Cart.objects.get_or_create(tenant=request.tenant, customer=cust)

    if request.method == "GET":
        items = [
            {
                "id": ci.id,
                "menu_item_id": ci.menu_item_id,
                "name": ci.menu_item.name,
                "price_pkr": str(ci.menu_item.price_pkr),
                "quantity": ci.quantity,
                "line_total_pkr": str(ci.menu_item.price_pkr * ci.quantity),
            }
            for ci in cart.items.select_related("menu_item")
        ]
        return json_ok({"cart_id": cart.id, "restaurant_id": cart.restaurant_id, "items": items})

    if request.method == "DELETE":
        cart.items.all().delete()
        cart.restaurant = None
        cart.save()
        return json_ok({"cleared": True})

    data = parse_json_body(request)
    if data is None:
        return json_err("Invalid JSON body.")
    mi = MenuItem.objects.filter(id=data.get("menu_item_id"), tenant=request.tenant, is_available=True).select_related("menu__restaurant").first()
    if not mi:
        return json_err("Menu item not found or unavailable.", status=404)
    qty = int(data.get("quantity", 1))
    if qty < 1:
        return json_err("Quantity must be at least 1.")

    rest = mi.menu.restaurant
    if cart.restaurant_id and cart.restaurant_id != rest.id:
        cart.items.all().delete()
    cart.restaurant = rest
    cart.save()

    ci, created = CartItem.objects.get_or_create(
        tenant=request.tenant, cart=cart, menu_item=mi, defaults={"quantity": qty}
    )
    if not created:
        ci.quantity += qty
        ci.save()
    return json_ok({"item": {"id": ci.id, "menu_item_id": mi.id, "quantity": ci.quantity}}, status=201)


# --- Module 11: Orders (Step-by-step: placed -> accepted -> picked -> delivered; no hard delete) ---
@require_roles(User.ROLE_ADMIN, User.ROLE_RESTAURANT, User.ROLE_RIDER, User.ROLE_CUSTOMER)
@require_http_methods(["GET", "POST"])
def orders_list_create(request):
    if request.method == "GET":
        qs = Order.objects.filter(tenant=request.tenant).select_related("customer", "restaurant")
        if request.user.role == User.ROLE_CUSTOMER:
            qs = qs.filter(customer__user=request.user)
        page_obj, meta = paginate_and_filter(
            request, qs, search_fields=("id", "customer__full_name", "restaurant__name"), filter_fields=("status", "restaurant_id"), default_sort="-created_at"
        )
        items = [
            {
                "id": o.id,
                "customer_name": o.customer.full_name,
                "restaurant_id": o.restaurant_id,
                "restaurant_name": o.restaurant.name,
                "status": o.status,
                "total_pkr": str(o.total_pkr),
                "cancel_reason": o.cancel_reason,
                "created_at": o.created_at.isoformat(),
            }
            for o in page_obj.object_list
        ]
        return json_ok({"results": items, "meta": meta})

    data = parse_json_body(request)
    if data is None:
        return json_err("Invalid JSON body.")
    cust = _get_or_create_customer(request.user, request.tenant)
    rest = Restaurant.objects.filter(id=data.get("restaurant_id"), tenant=request.tenant).first()
    if not rest:
        return json_err("Restaurant not found.", status=404)
    raw_items = data.get("items") or []
    if not raw_items:
        return json_err("Order must contain at least one item.")

    with transaction.atomic():
        subtotal = Decimal("0.00")
        order_items_to_create = []
        for entry in raw_items:
            mi = MenuItem.objects.filter(id=entry.get("menu_item_id"), tenant=request.tenant).first()
            qty = int(entry.get("quantity", 1))
            if not mi or qty < 1:
                return json_err("Invalid menu_item_id or quantity.")
            subtotal += mi.price_pkr * qty
            order_items_to_create.append((mi, qty, mi.price_pkr))

        discount = Decimal("0.00")
        coupon = None
        code = (data.get("coupon_code") or "").strip().upper()
        if code:
            coupon = Coupon.objects.filter(tenant=request.tenant, code=code, is_active=True).first()
            if coupon:
                discount = min(subtotal * Decimal(coupon.discount_percent) / Decimal("100"), coupon.max_discount_pkr)

        delivery_fee = Decimal(str(data.get("delivery_fee_pkr", 100)))
        total = max(Decimal("0.00"), subtotal - discount + delivery_fee)

        addr = None
        if data.get("address_id"):
            addr = Address.objects.filter(id=data["address_id"], tenant=request.tenant, customer=cust).first()

        order = Order.objects.create(
            tenant=request.tenant,
            customer=cust,
            restaurant=rest,
            address=addr,
            coupon=coupon,
            status=Order.STATUS_PLACED,
            subtotal_pkr=subtotal,
            discount_pkr=discount,
            delivery_fee_pkr=delivery_fee,
            total_pkr=total,
        )
        for mi, qty, price in order_items_to_create:
            OrderItem.objects.create(tenant=request.tenant, order=order, menu_item=mi, quantity=qty, unit_price_pkr=price)
        KitchenQueue.objects.create(tenant=request.tenant, order=order, status=KitchenQueue.STATUS_QUEUED)
        log_audit(request, "create", "Order", order.id, {"total_pkr": str(total)})

    return json_ok({"item": {"id": order.id, "status": order.status, "total_pkr": str(order.total_pkr)}}, status=201)


@require_roles(User.ROLE_ADMIN, User.ROLE_RESTAURANT, User.ROLE_RIDER, User.ROLE_CUSTOMER)
@require_http_methods(["GET"])
def order_detail(request, pk):
    qs = Order.objects.filter(id=pk, tenant=request.tenant).select_related("customer", "restaurant")
    if request.user.role == User.ROLE_CUSTOMER:
        qs = qs.filter(customer__user=request.user)
    o = qs.first()
    if not o:
        return json_err("Order not found.", status=404)
    return json_ok(
        {
            "item": {
                "id": o.id,
                "customer_name": o.customer.full_name,
                "restaurant_name": o.restaurant.name,
                "status": o.status,
                "subtotal_pkr": str(o.subtotal_pkr),
                "discount_pkr": str(o.discount_pkr),
                "delivery_fee_pkr": str(o.delivery_fee_pkr),
                "total_pkr": str(o.total_pkr),
                "cancel_reason": o.cancel_reason,
                "items": [
                    {"name": oi.menu_item.name, "quantity": oi.quantity, "unit_price_pkr": str(oi.unit_price_pkr)}
                    for oi in o.items.select_related("menu_item")
                ],
            }
        }
    )


@require_roles(User.ROLE_ADMIN, User.ROLE_RESTAURANT, User.ROLE_RIDER)
@require_http_methods(["POST"])
def order_advance_status(request, pk):
    """Enforces step-by-step status: placed -> accepted -> picked -> delivered."""
    data = parse_json_body(request) or {}
    target_status = data.get("status")
    with transaction.atomic():
        o = Order.objects.select_for_update().filter(id=pk, tenant=request.tenant).first()
        if not o:
            return json_err("Order not found.", status=404)
        expected_next = Order.VALID_TRANSITIONS.get(o.status)
        if not expected_next or target_status != expected_next:
            return json_err(
                f"Invalid status transition from '{o.status}' to '{target_status}'. Expected '{expected_next}'.",
                status=400,
            )
        o.status = target_status
        o.save(update_fields=["status", "updated_at"])
        Notification.objects.create(
            tenant=request.tenant,
            user=o.customer.user,
            title=f"Order #{o.id} {target_status.title()}",
            message=f"Your order from {o.restaurant.name} is now {target_status}.",
        )
        log_audit(request, "update", "Order", o.id, {"status": target_status})
    return json_ok({"item": {"id": o.id, "status": o.status}})


@require_roles(User.ROLE_ADMIN, User.ROLE_RESTAURANT, User.ROLE_CUSTOMER)
@require_http_methods(["POST"])
def order_cancel(request, pk):
    """No hard delete; cancels order with who, when, and why."""
    data = parse_json_body(request) or {}
    reason = (data.get("reason") or "").strip()
    if not reason:
        return json_err("Cancel reason is required.")
    with transaction.atomic():
        qs = Order.objects.select_for_update().filter(id=pk, tenant=request.tenant)
        if request.user.role == User.ROLE_CUSTOMER:
            qs = qs.filter(customer__user=request.user)
        o = qs.first()
        if not o:
            return json_err("Order not found.", status=404)
        if o.status in (Order.STATUS_DELIVERED, Order.STATUS_CANCELLED):
            return json_err(f"Cannot cancel order in '{o.status}' state.")
        o.status = Order.STATUS_CANCELLED
        o.cancelled_by = request.user
        o.cancelled_at = timezone.now()
        o.cancel_reason = reason
        o.save()
        log_audit(request, "cancel", "Order", o.id, {"reason": reason})
    return json_ok({"item": {"id": o.id, "status": o.status, "cancel_reason": o.cancel_reason}})


# --- Module 12: Kitchen Queue ---
@require_roles(User.ROLE_ADMIN, User.ROLE_RESTAURANT)
@require_http_methods(["GET"])
def kitchen_queue_list(request):
    qs = KitchenQueue.objects.filter(tenant=request.tenant).select_related("order__restaurant", "order__customer")
    page_obj, meta = paginate_and_filter(request, qs, filter_fields=("status",), default_sort="created_at")
    items = [
        {
            "id": k.id,
            "order_id": k.order_id,
            "restaurant_name": k.order.restaurant.name,
            "customer_name": k.order.customer.full_name,
            "order_status": k.order.status,
            "status": k.status,
            "notes": k.notes,
        }
        for k in page_obj.object_list
    ]
    return json_ok({"results": items, "meta": meta})


@require_roles(User.ROLE_ADMIN, User.ROLE_RESTAURANT)
@require_http_methods(["POST", "PATCH"])
def kitchen_queue_update(request, pk):
    k = KitchenQueue.objects.filter(id=pk, tenant=request.tenant).first()
    if not k:
        return json_err("Kitchen ticket not found.", status=404)
    data = parse_json_body(request) or {}
    if data.get("status") in (KitchenQueue.STATUS_QUEUED, KitchenQueue.STATUS_PREPARING, KitchenQueue.STATUS_READY):
        k.status = data["status"]
    if "notes" in data:
        k.notes = (data["notes"] or "").strip()
    k.save()
    return json_ok({"item": {"id": k.id, "status": k.status, "notes": k.notes}})


# --- Module 20: Reviews ---
@require_roles(User.ROLE_ADMIN, User.ROLE_RESTAURANT, User.ROLE_CUSTOMER)
@require_http_methods(["GET", "POST"])
def reviews_list_create(request):
    if request.method == "GET":
        qs = Review.objects.filter(tenant=request.tenant).select_related("customer", "restaurant")
        page_obj, meta = paginate_and_filter(request, qs, search_fields=("comment", "restaurant__name"), filter_fields=("restaurant_id", "rating"))
        items = [{"id": r.id, "order_id": r.order_id, "customer_name": r.customer.full_name, "restaurant_name": r.restaurant.name, "rating": r.rating, "comment": r.comment} for r in page_obj.object_list]
        return json_ok({"results": items, "meta": meta})

    data = parse_json_body(request)
    if data is None:
        return json_err("Invalid JSON body.")
    cust = _get_or_create_customer(request.user, request.tenant)
    order = Order.objects.filter(id=data.get("order_id"), tenant=request.tenant, customer=cust).first()
    if not order:
        return json_err("Order not found.", status=404)
    rating = int(data.get("rating", 5))
    if rating < 1 or rating > 5:
        return json_err("Rating must be 1..5.")
    r, _ = Review.objects.update_or_create(
        tenant=request.tenant,
        order=order,
        defaults={"customer": cust, "restaurant": order.restaurant, "rating": rating, "comment": (data.get("comment") or "").strip()},
    )
    return json_ok({"item": {"id": r.id, "rating": r.rating, "comment": r.comment}}, status=201)
