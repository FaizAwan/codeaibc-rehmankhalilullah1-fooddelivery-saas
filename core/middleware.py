from django.http import JsonResponse


class TenantMiddleware:
    """Attaches request.tenant and blocks unpaid/expired tenants on API routes."""

    EXEMPT_PREFIXES = (
        "/api/auth/",
        "/api/tenants/signup/",
        "/api/subscriptions/",
        "/api/plans/",
        "/api/health/",
        "/admin/",
        "/static/",
        "/media/",
    )

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        user = getattr(request, "user", None)
        if user and user.is_authenticated:
            request.tenant = user.tenant
        else:
            request.tenant = None

        path = request.path
        if path.startswith("/api/") and not any(path.startswith(p) for p in self.EXEMPT_PREFIXES):
            if user and user.is_authenticated and user.role != "super_admin":
                tenant = request.tenant
                if not tenant or not tenant.is_subscription_valid():
                    return JsonResponse(
                        {
                            "error": "Subscription inactive or expired. Please complete your PKR 6,000/month payment.",
                            "code": "SUBSCRIPTION_REQUIRED",
                        },
                        status=402,
                    )

        return self.get_response(request)
