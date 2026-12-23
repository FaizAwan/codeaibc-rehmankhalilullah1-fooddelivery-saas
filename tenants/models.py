from django.db import models
from django.utils import timezone


class Plan(models.Model):
    """Module 28: SaaS Subscription Plans (e.g. Standard PKR 6,000/month)."""

    name = models.CharField(max_length=100, unique=True)
    price_pkr = models.DecimalField(max_digits=10, decimal_places=2, default=6000.00)
    duration_days = models.PositiveIntegerField(default=30)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["price_pkr"]

    def __str__(self):
        return f"{self.name} (PKR {self.price_pkr})"


class Tenant(models.Model):
    """Module 27: Business (Tenant) in the multi-tenant SaaS."""

    STATUS_PENDING = "pending"
    STATUS_ACTIVE = "active"
    STATUS_EXPIRED = "expired"
    STATUS_SUSPENDED = "suspended"
    STATUS_CHOICES = [
        (STATUS_PENDING, "Pending Payment"),
        (STATUS_ACTIVE, "Active"),
        (STATUS_EXPIRED, "Expired"),
        (STATUS_SUSPENDED, "Suspended"),
    ]

    name = models.CharField(max_length=150)
    slug = models.SlugField(max_length=150, unique=True)
    owner_email = models.EmailField()
    phone = models.CharField(max_length=20, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_PENDING, db_index=True)
    subscription_expires_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["slug", "status"])]

    def is_subscription_valid(self):
        if self.status != self.STATUS_ACTIVE:
            return False
        if self.subscription_expires_at and self.subscription_expires_at < timezone.now():
            return False
        return True

    def __str__(self):
        return f"{self.name} ({self.status})"


class Subscription(models.Model):
    """Module 29: Tenant Subscriptions. No hard delete; use cancel."""

    STATUS_PENDING = "pending"
    STATUS_ACTIVE = "active"
    STATUS_CANCELLED = "cancelled"
    STATUS_EXPIRED = "expired"
    STATUS_CHOICES = [
        (STATUS_PENDING, "Pending"),
        (STATUS_ACTIVE, "Active"),
        (STATUS_CANCELLED, "Cancelled"),
        (STATUS_EXPIRED, "Expired"),
    ]

    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="subscriptions", db_index=True)
    plan = models.ForeignKey(Plan, on_delete=models.PROTECT, related_name="subscriptions")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_PENDING, db_index=True)
    starts_at = models.DateTimeField(null=True, blank=True)
    ends_at = models.DateTimeField(null=True, blank=True)
    cancelled_at = models.DateTimeField(null=True, blank=True)
    cancelled_by = models.ForeignKey(
        "core.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="cancelled_subscriptions"
    )
    cancel_reason = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["tenant", "status"])]

    def __str__(self):
        return f"{self.tenant.name} - {self.plan.name} ({self.status})"


class SubscriptionPayment(models.Model):
    """Module 30: Subscription Payments (PKR 6,000/mo via JazzCash, EasyPaisa, Card, Bank Transfer).
    Never marked paid without verified callback or super_admin approval. No hard delete; use reverse.
    """

    METHOD_JAZZCASH = "jazzcash"
    METHOD_EASYPAISA = "easypaisa"
    METHOD_CARD = "card"
    METHOD_BANK = "bank_transfer"
    METHOD_CHOICES = [
        (METHOD_JAZZCASH, "JazzCash"),
        (METHOD_EASYPAISA, "EasyPaisa"),
        (METHOD_CARD, "Card"),
        (METHOD_BANK, "Bank Transfer"),
    ]

    STATUS_PENDING = "pending"
    STATUS_PAID = "paid"
    STATUS_FAILED = "failed"
    STATUS_REVERSED = "reversed"
    STATUS_CHOICES = [
        (STATUS_PENDING, "Pending"),
        (STATUS_PAID, "Paid"),
        (STATUS_FAILED, "Failed"),
        (STATUS_REVERSED, "Reversed"),
    ]

    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="subscription_payments", db_index=True)
    subscription = models.ForeignKey(Subscription, on_delete=models.PROTECT, related_name="payments")
    amount_pkr = models.DecimalField(max_digits=10, decimal_places=2, default=6000.00)
    method = models.CharField(max_length=20, choices=METHOD_CHOICES)
    reference_no = models.CharField(max_length=120, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_PENDING, db_index=True)
    verified_by_callback = models.BooleanField(default=False)
    approved_by = models.ForeignKey(
        "core.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="approved_sub_payments"
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    reversed_by = models.ForeignKey(
        "core.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="reversed_sub_payments"
    )
    reversed_at = models.DateTimeField(null=True, blank=True)
    reverse_reason = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["tenant", "status"])]

    def __str__(self):
        return f"{self.tenant.name} PKR {self.amount_pkr} ({self.method} - {self.status})"
