from django.db import models
from core.models import TenantScopedModel, User


class Payment(TenantScopedModel):
    """Module 17: Order Payments. No hard delete; use reverse."""

    METHOD_COD = "cod"
    METHOD_JAZZCASH = "jazzcash"
    METHOD_EASYPAISA = "easypaisa"
    METHOD_CARD = "card"
    METHOD_CHOICES = [
        (METHOD_COD, "Cash on Delivery"),
        (METHOD_JAZZCASH, "JazzCash"),
        (METHOD_EASYPAISA, "EasyPaisa"),
        (METHOD_CARD, "Card"),
    ]

    STATUS_PENDING = "pending"
    STATUS_PAID = "paid"
    STATUS_REVERSED = "reversed"
    STATUS_CHOICES = [
        (STATUS_PENDING, "Pending"),
        (STATUS_PAID, "Paid"),
        (STATUS_REVERSED, "Reversed"),
    ]

    order = models.ForeignKey("ordering.Order", on_delete=models.PROTECT, related_name="payments")
    amount_pkr = models.DecimalField(max_digits=10, decimal_places=2)
    method = models.CharField(max_length=20, choices=METHOD_CHOICES, default=METHOD_COD)
    reference_no = models.CharField(max_length=120, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_PENDING, db_index=True)
    verified_by_callback = models.BooleanField(default=False)
    approved_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="approved_payments")
    reversed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="reversed_payments")
    reversed_at = models.DateTimeField(null=True, blank=True)
    reverse_reason = models.TextField(blank=True)

    class Meta:
        ordering = ["-created_at"]


class Refund(TenantScopedModel):
    """Module 18: Refunds. No hard delete; use reverse."""

    STATUS_PENDING = "pending"
    STATUS_APPROVED = "approved"
    STATUS_REVERSED = "reversed"
    STATUS_CHOICES = [
        (STATUS_PENDING, "Pending"),
        (STATUS_APPROVED, "Approved"),
        (STATUS_REVERSED, "Reversed"),
    ]

    order = models.ForeignKey("ordering.Order", on_delete=models.PROTECT, related_name="refunds")
    amount_pkr = models.DecimalField(max_digits=10, decimal_places=2)
    reason = models.TextField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_PENDING, db_index=True)
    reversed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="reversed_refunds")
    reversed_at = models.DateTimeField(null=True, blank=True)
    reverse_reason = models.TextField(blank=True)

    class Meta:
        ordering = ["-created_at"]


class RestaurantSettlement(TenantScopedModel):
    """Module 19: Restaurant Settlements. No hard delete; use reverse."""

    STATUS_PENDING = "pending"
    STATUS_PAID = "paid"
    STATUS_REVERSED = "reversed"
    STATUS_CHOICES = [
        (STATUS_PENDING, "Pending"),
        (STATUS_PAID, "Paid"),
        (STATUS_REVERSED, "Reversed"),
    ]

    restaurant = models.ForeignKey("catalog.Restaurant", on_delete=models.PROTECT, related_name="settlements")
    amount_pkr = models.DecimalField(max_digits=10, decimal_places=2)
    period_label = models.CharField(max_length=80)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_PENDING, db_index=True)
    reversed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="reversed_settlements")
    reversed_at = models.DateTimeField(null=True, blank=True)
    reverse_reason = models.TextField(blank=True)

    class Meta:
        ordering = ["-created_at"]
