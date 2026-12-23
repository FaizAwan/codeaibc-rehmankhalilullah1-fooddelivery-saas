from decimal import Decimal, InvalidOperation
from django.views.decorators.http import require_http_methods

from catalog.models import AddOn, Branch, Deal, DeliveryZone, Menu, MenuItem, OpeningHour, Restaurant
from core.models import User
from core.utils import (
    json_err,
    json_ok,
    log_audit,
    paginate_and_filter,
    parse_json_body,
    require_roles,
    validate_image_upload,
)

ALL_TENANT_ROLES = (User.ROLE_ADMIN, User.ROLE_RESTAURANT, User.ROLE_RIDER, User.ROLE_CUSTOMER)
MANAGE_ROLES = (User.ROLE_ADMIN, User.ROLE_RESTAURANT)


def _decimal(val, default=None):
    try:
        return Decimal(str(val))
    except (InvalidOperation, TypeError, ValueError):
        return default


# --- Module 1: Restaurants ---
@require_roles(*ALL_TENANT_ROLES)
@require_http_methods(["GET", "POST"])
def restaurants_list_create(request):
    if request.method == "GET":
        qs = Restaurant.objects.filter(tenant=request.tenant)
        page_obj, meta = paginate_and_filter(
            request, qs, search_fields=("name", "cuisine_type", "address"), filter_fields=("is_active",), default_sort="name"
        )
        items = [
            {
                "id": r.id,
                "name": r.name,
                "cuisine_type": r.cuisine_type,
                "phone": r.phone,
                "address": r.address,
                "is_active": r.is_active,
                "logo": r.logo.url if r.logo else None,
            }
            for r in page_obj.object_list
        ]
        return json_ok({"results": items, "meta": meta})

    if request.user.role not in MANAGE_ROLES:
        return json_err("Permission denied.", status=403)
    if request.content_type and "multipart/form-data" in request.content_type:
        data = request.POST
        logo = request.FILES.get("logo")
        err = validate_image_upload(logo)
        if err:
            return json_err(err)
    else:
        data = parse_json_body(request)
        if data is None:
            return json_err("Invalid JSON body.")
        logo = None

    name = (data.get("name") or "").strip()
    if not name:
        return json_err("Restaurant name is required.")
    if Restaurant.objects.filter(tenant=request.tenant, name=name).exists():
        return json_err("Restaurant with this name already exists.")

    r = Restaurant.objects.create(
        tenant=request.tenant,
        owner=request.user,
        name=name,
        cuisine_type=(data.get("cuisine_type") or "").strip(),
        phone=(data.get("phone") or "").strip(),
        address=(data.get("address") or "").strip(),
        logo=logo,
        is_active=str(data.get("is_active", True)).lower() in ("true", "1"),
    )
    log_audit(request, "create", "Restaurant", r.id, {"name": r.name})
    return json_ok({"item": {"id": r.id, "name": r.name, "cuisine_type": r.cuisine_type, "is_active": r.is_active}}, status=201)


@require_roles(*ALL_TENANT_ROLES)
@require_http_methods(["GET", "PUT", "PATCH", "DELETE"])
def restaurant_detail(request, pk):
    r = Restaurant.objects.filter(id=pk, tenant=request.tenant).first()
    if not r:
        return json_err("Restaurant not found.", status=404)
    if request.method == "GET":
        return json_ok(
            {
                "item": {
                    "id": r.id,
                    "name": r.name,
                    "cuisine_type": r.cuisine_type,
                    "phone": r.phone,
                    "address": r.address,
                    "is_active": r.is_active,
                    "logo": r.logo.url if r.logo else None,
                }
            }
        )
    if request.user.role not in MANAGE_ROLES:
        return json_err("Permission denied.", status=403)
    if request.method in ("PUT", "PATCH"):
        data = parse_json_body(request)
        if data is None:
            return json_err("Invalid JSON body.")
        for f in ("name", "cuisine_type", "phone", "address"):
            if f in data:
                setattr(r, f, (data[f] or "").strip())
        if "is_active" in data:
            r.is_active = bool(data["is_active"])
        r.save()
        log_audit(request, "update", "Restaurant", r.id)
        return json_ok({"item": {"id": r.id, "name": r.name, "is_active": r.is_active}})
    r.delete()
    log_audit(request, "delete", "Restaurant", pk)
    return json_ok({"deleted": True})


# --- Module 22: Branches ---
@require_roles(*ALL_TENANT_ROLES)
@require_http_methods(["GET", "POST"])
def branches_list_create(request):
    if request.method == "GET":
        qs = Branch.objects.filter(tenant=request.tenant).select_related("restaurant")
        page_obj, meta = paginate_and_filter(
            request, qs, search_fields=("name", "address"), filter_fields=("restaurant_id", "is_active"), default_sort="name"
        )
        items = [
            {
                "id": b.id,
                "restaurant_id": b.restaurant_id,
                "restaurant_name": b.restaurant.name,
                "name": b.name,
                "address": b.address,
                "phone": b.phone,
                "is_active": b.is_active,
            }
            for b in page_obj.object_list
        ]
        return json_ok({"results": items, "meta": meta})

    if request.user.role not in MANAGE_ROLES:
        return json_err("Permission denied.", status=403)
    data = parse_json_body(request)
    if data is None:
        return json_err("Invalid JSON body.")
    rest = Restaurant.objects.filter(id=data.get("restaurant_id"), tenant=request.tenant).first()
    if not rest:
        return json_err("Restaurant not found.", status=404)
    name = (data.get("name") or "").strip()
    address = (data.get("address") or "").strip()
    if not name or not address:
        return json_err("name and address are required.")
    b = Branch.objects.create(
        tenant=request.tenant, restaurant=rest, name=name, address=address, phone=(data.get("phone") or "").strip()
    )
    log_audit(request, "create", "Branch", b.id)
    return json_ok({"item": {"id": b.id, "name": b.name, "restaurant_id": b.restaurant_id}}, status=201)


@require_roles(*ALL_TENANT_ROLES)
@require_http_methods(["GET", "PUT", "PATCH", "DELETE"])
def branch_detail(request, pk):
    b = Branch.objects.filter(id=pk, tenant=request.tenant).first()
    if not b:
        return json_err("Branch not found.", status=404)
    if request.method == "GET":
        return json_ok({"item": {"id": b.id, "restaurant_id": b.restaurant_id, "name": b.name, "address": b.address, "phone": b.phone, "is_active": b.is_active}})
    if request.user.role not in MANAGE_ROLES:
        return json_err("Permission denied.", status=403)
    if request.method in ("PUT", "PATCH"):
        data = parse_json_body(request)
        if data is None:
            return json_err("Invalid JSON body.")
        for f in ("name", "address", "phone"):
            if f in data:
                setattr(b, f, (data[f] or "").strip())
        if "is_active" in data:
            b.is_active = bool(data["is_active"])
        b.save()
        log_audit(request, "update", "Branch", b.id)
        return json_ok({"item": {"id": b.id, "name": b.name, "is_active": b.is_active}})
    b.delete()
    log_audit(request, "delete", "Branch", pk)
    return json_ok({"deleted": True})


# --- Module 2: Menus ---
@require_roles(*ALL_TENANT_ROLES)
@require_http_methods(["GET", "POST"])
def menus_list_create(request):
    if request.method == "GET":
        qs = Menu.objects.filter(tenant=request.tenant).select_related("restaurant")
        page_obj, meta = paginate_and_filter(
            request, qs, search_fields=("name", "description"), filter_fields=("restaurant_id", "is_active"), default_sort="name"
        )
        items = [
            {
                "id": m.id,
                "restaurant_id": m.restaurant_id,
                "restaurant_name": m.restaurant.name,
                "name": m.name,
                "description": m.description,
                "is_active": m.is_active,
            }
            for m in page_obj.object_list
        ]
        return json_ok({"results": items, "meta": meta})

    if request.user.role not in MANAGE_ROLES:
        return json_err("Permission denied.", status=403)
    data = parse_json_body(request)
    if data is None:
        return json_err("Invalid JSON body.")
    rest = Restaurant.objects.filter(id=data.get("restaurant_id"), tenant=request.tenant).first()
    if not rest:
        return json_err("Restaurant not found.", status=404)
    name = (data.get("name") or "").strip()
    if not name:
        return json_err("Menu name is required.")
    m = Menu.objects.create(
        tenant=request.tenant, restaurant=rest, name=name, description=(data.get("description") or "").strip()
    )
    log_audit(request, "create", "Menu", m.id)
    return json_ok({"item": {"id": m.id, "name": m.name, "restaurant_id": m.restaurant_id}}, status=201)


@require_roles(*ALL_TENANT_ROLES)
@require_http_methods(["GET", "PUT", "PATCH", "DELETE"])
def menu_detail(request, pk):
    m = Menu.objects.filter(id=pk, tenant=request.tenant).first()
    if not m:
        return json_err("Menu not found.", status=404)
    if request.method == "GET":
        return json_ok({"item": {"id": m.id, "restaurant_id": m.restaurant_id, "name": m.name, "description": m.description, "is_active": m.is_active}})
    if request.user.role not in MANAGE_ROLES:
        return json_err("Permission denied.", status=403)
    if request.method in ("PUT", "PATCH"):
        data = parse_json_body(request)
        if data is None:
            return json_err("Invalid JSON body.")
        for f in ("name", "description"):
            if f in data:
                setattr(m, f, (data[f] or "").strip())
        if "is_active" in data:
            m.is_active = bool(data["is_active"])
        m.save()
        log_audit(request, "update", "Menu", m.id)
        return json_ok({"item": {"id": m.id, "name": m.name, "is_active": m.is_active}})
    m.delete()
    log_audit(request, "delete", "Menu", pk)
    return json_ok({"deleted": True})


# --- Module 3: Menu Items ---
@require_roles(*ALL_TENANT_ROLES)
@require_http_methods(["GET", "POST"])
def menu_items_list_create(request):
    if request.method == "GET":
        qs = MenuItem.objects.filter(tenant=request.tenant).select_related("menu__restaurant")
        page_obj, meta = paginate_and_filter(
            request,
            qs,
            search_fields=("name", "description"),
            filter_fields=("menu_id", "menu__restaurant_id", "is_available"),
            default_sort="name",
        )
        items = [
            {
                "id": i.id,
                "menu_id": i.menu_id,
                "menu_name": i.menu.name,
                "restaurant_id": i.menu.restaurant_id,
                "restaurant_name": i.menu.restaurant.name,
                "name": i.name,
                "description": i.description,
                "price_pkr": str(i.price_pkr),
                "is_available": i.is_available,
                "image": i.image.url if i.image else None,
            }
            for i in page_obj.object_list
        ]
        return json_ok({"results": items, "meta": meta})

    if request.user.role not in MANAGE_ROLES:
        return json_err("Permission denied.", status=403)
    if request.content_type and "multipart/form-data" in request.content_type:
        data = request.POST
        image = request.FILES.get("image")
        err = validate_image_upload(image)
        if err:
            return json_err(err)
    else:
        data = parse_json_body(request)
        if data is None:
            return json_err("Invalid JSON body.")
        image = None

    menu = Menu.objects.filter(id=data.get("menu_id"), tenant=request.tenant).first()
    if not menu:
        return json_err("Menu not found.", status=404)
    name = (data.get("name") or "").strip()
    price = _decimal(data.get("price_pkr"))
    if not name or price is None or price < 0:
        return json_err("Valid name and non-negative price_pkr are required.")

    i = MenuItem.objects.create(
        tenant=request.tenant,
        menu=menu,
        name=name,
        description=(data.get("description") or "").strip(),
        price_pkr=price,
        image=image,
        is_available=str(data.get("is_available", True)).lower() in ("true", "1"),
    )
    log_audit(request, "create", "MenuItem", i.id)
    return json_ok({"item": {"id": i.id, "name": i.name, "price_pkr": str(i.price_pkr)}}, status=201)


@require_roles(*ALL_TENANT_ROLES)
@require_http_methods(["GET", "PUT", "PATCH", "DELETE"])
def menu_item_detail(request, pk):
    i = MenuItem.objects.filter(id=pk, tenant=request.tenant).first()
    if not i:
        return json_err("Menu item not found.", status=404)
    if request.method == "GET":
        return json_ok(
            {
                "item": {
                    "id": i.id,
                    "menu_id": i.menu_id,
                    "name": i.name,
                    "description": i.description,
                    "price_pkr": str(i.price_pkr),
                    "is_available": i.is_available,
                }
            }
        )
    if request.user.role not in MANAGE_ROLES:
        return json_err("Permission denied.", status=403)
    if request.method in ("PUT", "PATCH"):
        data = parse_json_body(request)
        if data is None:
            return json_err("Invalid JSON body.")
        for f in ("name", "description"):
            if f in data:
                setattr(i, f, (data[f] or "").strip())
        if "price_pkr" in data:
            p = _decimal(data["price_pkr"])
            if p is None or p < 0:
                return json_err("Invalid price_pkr.")
            i.price_pkr = p
        if "is_available" in data:
            i.is_available = bool(data["is_available"])
        i.save()
        log_audit(request, "update", "MenuItem", i.id)
        return json_ok({"item": {"id": i.id, "name": i.name, "price_pkr": str(i.price_pkr), "is_available": i.is_available}})
    i.delete()
    log_audit(request, "delete", "MenuItem", pk)
    return json_ok({"deleted": True})


# --- Module 4: Add-ons ---
@require_roles(*ALL_TENANT_ROLES)
@require_http_methods(["GET", "POST"])
def addons_list_create(request):
    if request.method == "GET":
        qs = AddOn.objects.filter(tenant=request.tenant).select_related("menu_item")
        page_obj, meta = paginate_and_filter(
            request, qs, search_fields=("name",), filter_fields=("menu_item_id", "is_available"), default_sort="name"
        )
        items = [
            {
                "id": a.id,
                "menu_item_id": a.menu_item_id,
                "menu_item_name": a.menu_item.name,
                "name": a.name,
                "price_pkr": str(a.price_pkr),
                "is_available": a.is_available,
            }
            for a in page_obj.object_list
        ]
        return json_ok({"results": items, "meta": meta})

    if request.user.role not in MANAGE_ROLES:
        return json_err("Permission denied.", status=403)
    data = parse_json_body(request)
    if data is None:
        return json_err("Invalid JSON body.")
    item = MenuItem.objects.filter(id=data.get("menu_item_id"), tenant=request.tenant).first()
    if not item:
        return json_err("Menu item not found.", status=404)
    name = (data.get("name") or "").strip()
    price = _decimal(data.get("price_pkr", 0))
    if not name or price is None or price < 0:
        return json_err("Valid name and non-negative price_pkr are required.")
    a = AddOn.objects.create(tenant=request.tenant, menu_item=item, name=name, price_pkr=price)
    log_audit(request, "create", "AddOn", a.id)
    return json_ok({"item": {"id": a.id, "name": a.name, "price_pkr": str(a.price_pkr)}}, status=201)


@require_roles(*ALL_TENANT_ROLES)
@require_http_methods(["GET", "PUT", "PATCH", "DELETE"])
def addon_detail(request, pk):
    a = AddOn.objects.filter(id=pk, tenant=request.tenant).first()
    if not a:
        return json_err("Add-on not found.", status=404)
    if request.method == "GET":
        return json_ok({"item": {"id": a.id, "menu_item_id": a.menu_item_id, "name": a.name, "price_pkr": str(a.price_pkr), "is_available": a.is_available}})
    if request.user.role not in MANAGE_ROLES:
        return json_err("Permission denied.", status=403)
    if request.method in ("PUT", "PATCH"):
        data = parse_json_body(request)
        if data is None:
            return json_err("Invalid JSON body.")
        if "name" in data:
            a.name = (data["name"] or "").strip()
        if "price_pkr" in data:
            p = _decimal(data["price_pkr"])
            if p is None or p < 0:
                return json_err("Invalid price_pkr.")
            a.price_pkr = p
        if "is_available" in data:
            a.is_available = bool(data["is_available"])
        a.save()
        log_audit(request, "update", "AddOn", a.id)
        return json_ok({"item": {"id": a.id, "name": a.name, "price_pkr": str(a.price_pkr)}})
    a.delete()
    log_audit(request, "delete", "AddOn", pk)
    return json_ok({"deleted": True})


# --- Module 5: Deals ---
@require_roles(*ALL_TENANT_ROLES)
@require_http_methods(["GET", "POST"])
def deals_list_create(request):
    if request.method == "GET":
        qs = Deal.objects.filter(tenant=request.tenant).select_related("restaurant")
        page_obj, meta = paginate_and_filter(
            request, qs, search_fields=("title", "description"), filter_fields=("restaurant_id", "is_active"), default_sort="title"
        )
        items = [
            {
                "id": d.id,
                "restaurant_id": d.restaurant_id,
                "restaurant_name": d.restaurant.name,
                "title": d.title,
                "description": d.description,
                "price_pkr": str(d.price_pkr),
                "is_active": d.is_active,
            }
            for d in page_obj.object_list
        ]
        return json_ok({"results": items, "meta": meta})

    if request.user.role not in MANAGE_ROLES:
        return json_err("Permission denied.", status=403)
    data = parse_json_body(request)
    if data is None:
        return json_err("Invalid JSON body.")
    rest = Restaurant.objects.filter(id=data.get("restaurant_id"), tenant=request.tenant).first()
    if not rest:
        return json_err("Restaurant not found.", status=404)
    title = (data.get("title") or "").strip()
    price = _decimal(data.get("price_pkr"))
    if not title or price is None or price < 0:
        return json_err("Valid title and non-negative price_pkr are required.")
    d = Deal.objects.create(
        tenant=request.tenant, restaurant=rest, title=title, description=(data.get("description") or "").strip(), price_pkr=price
    )
    log_audit(request, "create", "Deal", d.id)
    return json_ok({"item": {"id": d.id, "title": d.title, "price_pkr": str(d.price_pkr)}}, status=201)


@require_roles(*ALL_TENANT_ROLES)
@require_http_methods(["GET", "PUT", "PATCH", "DELETE"])
def deal_detail(request, pk):
    d = Deal.objects.filter(id=pk, tenant=request.tenant).first()
    if not d:
        return json_err("Deal not found.", status=404)
    if request.method == "GET":
        return json_ok({"item": {"id": d.id, "restaurant_id": d.restaurant_id, "title": d.title, "description": d.description, "price_pkr": str(d.price_pkr), "is_active": d.is_active}})
    if request.user.role not in MANAGE_ROLES:
        return json_err("Permission denied.", status=403)
    if request.method in ("PUT", "PATCH"):
        data = parse_json_body(request)
        if data is None:
            return json_err("Invalid JSON body.")
        for f in ("title", "description"):
            if f in data:
                setattr(d, f, (data[f] or "").strip())
        if "price_pkr" in data:
            p = _decimal(data["price_pkr"])
            if p is None or p < 0:
                return json_err("Invalid price_pkr.")
            d.price_pkr = p
        if "is_active" in data:
            d.is_active = bool(data["is_active"])
        d.save()
        log_audit(request, "update", "Deal", d.id)
        return json_ok({"item": {"id": d.id, "title": d.title, "price_pkr": str(d.price_pkr)}})
    d.delete()
    log_audit(request, "delete", "Deal", pk)
    return json_ok({"deleted": True})


# --- Module 6: Opening Hours ---
@require_roles(*ALL_TENANT_ROLES)
@require_http_methods(["GET", "POST"])
def opening_hours_list_create(request):
    if request.method == "GET":
        qs = OpeningHour.objects.filter(tenant=request.tenant).select_related("restaurant")
        page_obj, meta = paginate_and_filter(
            request, qs, filter_fields=("restaurant_id", "day_of_week", "is_closed"), default_sort="day_of_week"
        )
        items = [
            {
                "id": h.id,
                "restaurant_id": h.restaurant_id,
                "restaurant_name": h.restaurant.name,
                "day_of_week": h.day_of_week,
                "open_time": h.open_time.strftime("%H:%M"),
                "close_time": h.close_time.strftime("%H:%M"),
                "is_closed": h.is_closed,
            }
            for h in page_obj.object_list
        ]
        return json_ok({"results": items, "meta": meta})

    if request.user.role not in MANAGE_ROLES:
        return json_err("Permission denied.", status=403)
    data = parse_json_body(request)
    if data is None:
        return json_err("Invalid JSON body.")
    rest = Restaurant.objects.filter(id=data.get("restaurant_id"), tenant=request.tenant).first()
    if not rest:
        return json_err("Restaurant not found.", status=404)
    day = int(data.get("day_of_week", 0))
    if day < 0 or day > 6:
        return json_err("day_of_week must be 0..6.")
    h, _ = OpeningHour.objects.update_or_create(
        tenant=request.tenant,
        restaurant=rest,
        day_of_week=day,
        defaults={
            "open_time": data.get("open_time", "09:00"),
            "close_time": data.get("close_time", "23:00"),
            "is_closed": bool(data.get("is_closed", False)),
        },
    )
    log_audit(request, "create", "OpeningHour", h.id)
    return json_ok({"item": {"id": h.id, "day_of_week": h.day_of_week}}, status=201)


@require_roles(*ALL_TENANT_ROLES)
@require_http_methods(["GET", "PUT", "PATCH", "DELETE"])
def opening_hour_detail(request, pk):
    h = OpeningHour.objects.filter(id=pk, tenant=request.tenant).first()
    if not h:
        return json_err("Opening hour not found.", status=404)
    if request.method == "GET":
        return json_ok({"item": {"id": h.id, "restaurant_id": h.restaurant_id, "day_of_week": h.day_of_week, "open_time": h.open_time.strftime("%H:%M"), "close_time": h.close_time.strftime("%H:%M"), "is_closed": h.is_closed}})
    if request.user.role not in MANAGE_ROLES:
        return json_err("Permission denied.", status=403)
    if request.method in ("PUT", "PATCH"):
        data = parse_json_body(request)
        if data is None:
            return json_err("Invalid JSON body.")
        for f in ("open_time", "close_time"):
            if f in data:
                setattr(h, f, data[f])
        if "is_closed" in data:
            h.is_closed = bool(data["is_closed"])
        h.save()
        log_audit(request, "update", "OpeningHour", h.id)
        return json_ok({"item": {"id": h.id, "day_of_week": h.day_of_week}})
    h.delete()
    log_audit(request, "delete", "OpeningHour", pk)
    return json_ok({"deleted": True})


# --- Module 7: Delivery Zones ---
@require_roles(*ALL_TENANT_ROLES)
@require_http_methods(["GET", "POST"])
def delivery_zones_list_create(request):
    if request.method == "GET":
        qs = DeliveryZone.objects.filter(tenant=request.tenant).select_related("restaurant")
        page_obj, meta = paginate_and_filter(
            request, qs, search_fields=("name",), filter_fields=("restaurant_id", "is_active"), default_sort="name"
        )
        items = [
            {
                "id": z.id,
                "restaurant_id": z.restaurant_id,
                "restaurant_name": z.restaurant.name,
                "name": z.name,
                "delivery_fee_pkr": str(z.delivery_fee_pkr),
                "min_order_pkr": str(z.min_order_pkr),
                "is_active": z.is_active,
            }
            for z in page_obj.object_list
        ]
        return json_ok({"results": items, "meta": meta})

    if request.user.role not in MANAGE_ROLES:
        return json_err("Permission denied.", status=403)
    data = parse_json_body(request)
    if data is None:
        return json_err("Invalid JSON body.")
    rest = Restaurant.objects.filter(id=data.get("restaurant_id"), tenant=request.tenant).first()
    if not rest:
        return json_err("Restaurant not found.", status=404)
    name = (data.get("name") or "").strip()
    if not name:
        return json_err("Zone name is required.")
    z = DeliveryZone.objects.create(
        tenant=request.tenant,
        restaurant=rest,
        name=name,
        delivery_fee_pkr=_decimal(data.get("delivery_fee_pkr", 0), Decimal("0")),
        min_order_pkr=_decimal(data.get("min_order_pkr", 0), Decimal("0")),
    )
    log_audit(request, "create", "DeliveryZone", z.id)
    return json_ok({"item": {"id": z.id, "name": z.name, "delivery_fee_pkr": str(z.delivery_fee_pkr)}}, status=201)


@require_roles(*ALL_TENANT_ROLES)
@require_http_methods(["GET", "PUT", "PATCH", "DELETE"])
def delivery_zone_detail(request, pk):
    z = DeliveryZone.objects.filter(id=pk, tenant=request.tenant).first()
    if not z:
        return json_err("Delivery zone not found.", status=404)
    if request.method == "GET":
        return json_ok({"item": {"id": z.id, "restaurant_id": z.restaurant_id, "name": z.name, "delivery_fee_pkr": str(z.delivery_fee_pkr), "min_order_pkr": str(z.min_order_pkr), "is_active": z.is_active}})
    if request.user.role not in MANAGE_ROLES:
        return json_err("Permission denied.", status=403)
    if request.method in ("PUT", "PATCH"):
        data = parse_json_body(request)
        if data is None:
            return json_err("Invalid JSON body.")
        if "name" in data:
            z.name = (data["name"] or "").strip()
        if "delivery_fee_pkr" in data:
            z.delivery_fee_pkr = _decimal(data["delivery_fee_pkr"], z.delivery_fee_pkr)
        if "min_order_pkr" in data:
            z.min_order_pkr = _decimal(data["min_order_pkr"], z.min_order_pkr)
        if "is_active" in data:
            z.is_active = bool(data["is_active"])
        z.save()
        log_audit(request, "update", "DeliveryZone", z.id)
        return json_ok({"item": {"id": z.id, "name": z.name}})
    z.delete()
    log_audit(request, "delete", "DeliveryZone", pk)
    return json_ok({"deleted": True})
