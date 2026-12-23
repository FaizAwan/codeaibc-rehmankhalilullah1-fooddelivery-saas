from django.db import models
from django.db.models import Q
from core.models import TenantScopedModel, User


class Customer(TenantScopedModel):
    """Module 8: Customers."""

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="customer_profile")
    full_name = models.CharField(max_length=150)
    phone = models.CharField(max_length=20, blank=True)

    class Meta:
        ordering = ["full_name"]

    def __str__(self):
        return self.full_name


class Address(TenantScopedModel):
    """Module 9: Customer Addresses."""

    customer = models.ForeignKey(Customer, on_delete=models.CASCADE, related_name="addresses")
    label = models.CharField(max_length=60, default="Home")
    street = models.CharField(max_length=255)
    city = models.CharField(max_length=100, default="Lahore")
    is_default = models.BooleanField(default=False)

    class Meta:
        ordering = ["-is_default", "label"]

    def __str__(self):
        return f"{self.label}: {self.street}, {self.city}"


class Coupon(TenantScopedModel):
    """Module 16: Coupons."""

    code = models.CharField(max_length=40)
    discount_percent = models.PositiveSmallIntegerField(default=10)
    max_discount_pkr = models.DecimalField(max_digits=10, decimal_places=2, default=500)
    is_active = models.BooleanField(default=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["tenant", "code"], name="uniq_coupon_tenant_code"),
            models.CheckConstraint(condition=Q(discount_percent__lte=100), name="chk_coupon_pct_lte_100"),
        ]

    def __str__(self):
        return f"{self.code} ({self.discount_percent}%)"


class Cart(TenantScopedModel):
    """Module 10: Cart."""

    customer = models.OneToOneField(Customer, on_delete=models.CASCADE, related_name="cart")
    restaurant = models.ForeignKey("catalog.Restaurant", on_delete=models.SET_NULL, null=True, blank=True)

    def __str__(self):
        return f"Cart({self.customer.full_name})"


class CartItem(TenantScopedModel):
    cart = models.ForeignKey(Cart, on_delete=models.CASCADE, related_name="items")
    menu_item = models.ForeignKey("catalog.MenuItem", on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(default=1)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["cart", "menu_item"], name="uniq_cart_menuitem"),
            models.CheckConstraint(condition=Q(quantity__gte=1), name="chk_cartitem_qty_gte_1"),
        ]


class Order(TenantScopedModel):
    """Module 11: Orders.
    Step-by-step status: placed -> accepted -> picked -> delivered.
    No hard delete; use cancel with who, when, why.
    """

    STATUS_PLACED = "placed"
    STATUS_ACCEPTED = "accepted"
    STATUS_PICKED = "picked"
    STATUS_DELIVERED = "delivered"
    STATUS_CANCELLED = "cancelled"

    STATUS_CHOICES = [
        (STATUS_PLACED, "Placed"),
        (STATUS_ACCEPTED, "Accepted"),
        (STATUS_PICKED, "Picked"),
        (STATUS_DELIVERED, "Delivered"),
        (STATUS_CANCELLED, "Cancelled"),
    ]

    VALID_TRANSITIONS = {
        STATUS_PLACED: STATUS_ACCEPTED,
        STATUS_ACCEPTED: STATUS_PICKED,
        STATUS_PICKED: STATUS_DELIVERED,
    }

    customer = models.ForeignKey(Customer, on_delete=models.PROTECT, related_name="orders")
    restaurant = models.ForeignKey("catalog.Restaurant", on_delete=models.PROTECT, related_name="orders")
    address = models.ForeignKey(Address, on_delete=models.PROTECT, null=True, blank=True)
    coupon = models.ForeignKey(Coupon, on_delete=models.SET_NULL, null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_PLACED, db_index=True)
    subtotal_pkr = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    discount_pkr = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    delivery_fee_pkr = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    total_pkr = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    cancelled_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="cancelled_orders")
    cancelled_at = models.DateTimeField(null=True, blank=True)
    cancel_reason = models.TextField(blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["tenant", "status", "created_at"])]
        constraints = [
            models.CheckConstraint(condition=Q(total_pkr__gte=0), name="chk_order_total_gte_0"),
        ]

    def __str__(self):
        return f"Order#{self.id} ({self.status})"


class OrderItem(TenantScopedModel):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    menu_item = models.ForeignKey("catalog.MenuItem", on_delete=models.PROTECT)
    quantity = models.PositiveIntegerField(default=1)
    unit_price_pkr = models.DecimalField(max_digits=10, decimal_places=2)


class KitchenQueue(TenantScopedModel):
    """Module 12: Kitchen Queue."""

    STATUS_QUEUED = "queued"
    STATUS_PREPARING = "preparing"
    STATUS_READY = "ready"
    STATUS_CHOICES = [
        (STATUS_QUEUED, "Queued"),
        (STATUS_PREPARING, "Preparing"),
        (STATUS_READY, "Ready"),
    ]

    order = models.OneToOneField(Order, on_delete=models.CASCADE, related_name="kitchen_ticket")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_QUEUED, db_index=True)
    notes = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ["created_at"]


class Review(TenantScopedModel):
    """Module 20: Reviews."""

    order = models.OneToOneField(Order, on_delete=models.CASCADE, related_name="review")
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE, related_name="reviews")
    restaurant = models.ForeignKey("catalog.Restaurant", on_delete=models.CASCADE, related_name="reviews")
    rating = models.PositiveSmallIntegerField(default=5)
    comment = models.TextField(blank=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(condition=Q(rating__gte=1) & Q(rating__lte=5), name="chk_review_rating_1_5"),
        ]
