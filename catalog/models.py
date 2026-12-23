from django.db import models
from core.models import TenantScopedModel, User


class Restaurant(TenantScopedModel):
    """Module 1: Restaurants."""

    owner = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="restaurants")
    name = models.CharField(max_length=150)
    cuisine_type = models.CharField(max_length=100, blank=True)
    phone = models.CharField(max_length=20, blank=True)
    address = models.CharField(max_length=255, blank=True)
    logo = models.ImageField(upload_to="restaurants/", null=True, blank=True)
    is_active = models.BooleanField(default=True, db_index=True)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(fields=["tenant", "name"], name="uniq_restaurant_tenant_name"),
        ]
        indexes = [models.Index(fields=["tenant", "is_active"])]

    def __str__(self):
        return self.name


class Branch(TenantScopedModel):
    """Module 22: Restaurant Branches."""

    restaurant = models.ForeignKey(Restaurant, on_delete=models.CASCADE, related_name="branches")
    name = models.CharField(max_length=120)
    address = models.CharField(max_length=255)
    phone = models.CharField(max_length=20, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(fields=["tenant", "restaurant", "name"], name="uniq_branch_restaurant_name"),
        ]

    def __str__(self):
        return f"{self.restaurant.name} - {self.name}"


class Menu(TenantScopedModel):
    """Module 2: Menus."""

    restaurant = models.ForeignKey(Restaurant, on_delete=models.CASCADE, related_name="menus")
    name = models.CharField(max_length=120)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(fields=["tenant", "restaurant", "name"], name="uniq_menu_restaurant_name"),
        ]

    def __str__(self):
        return f"{self.restaurant.name} - {self.name}"


class MenuItem(TenantScopedModel):
    """Module 3: Menu Items."""

    menu = models.ForeignKey(Menu, on_delete=models.CASCADE, related_name="items")
    name = models.CharField(max_length=150)
    description = models.TextField(blank=True)
    price_pkr = models.DecimalField(max_digits=10, decimal_places=2)
    image = models.ImageField(upload_to="menu_items/", null=True, blank=True)
    is_available = models.BooleanField(default=True, db_index=True)

    class Meta:
        ordering = ["name"]
        indexes = [models.Index(fields=["tenant", "menu", "is_available"])]

    def __str__(self):
        return f"{self.name} (PKR {self.price_pkr})"


class AddOn(TenantScopedModel):
    """Module 4: Add-ons."""

    menu_item = models.ForeignKey(MenuItem, on_delete=models.CASCADE, related_name="addons")
    name = models.CharField(max_length=120)
    price_pkr = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    is_available = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return f"{self.name} (+PKR {self.price_pkr})"


class Deal(TenantScopedModel):
    """Module 5: Deals."""

    restaurant = models.ForeignKey(Restaurant, on_delete=models.CASCADE, related_name="deals")
    title = models.CharField(max_length=150)
    description = models.TextField(blank=True)
    price_pkr = models.DecimalField(max_digits=10, decimal_places=2)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["title"]

    def __str__(self):
        return f"{self.title} (PKR {self.price_pkr})"


class OpeningHour(TenantScopedModel):
    """Module 6: Opening Hours."""

    restaurant = models.ForeignKey(Restaurant, on_delete=models.CASCADE, related_name="opening_hours")
    day_of_week = models.PositiveSmallIntegerField()  # 0=Mon .. 6=Sun
    open_time = models.TimeField()
    close_time = models.TimeField()
    is_closed = models.BooleanField(default=False)

    class Meta:
        ordering = ["day_of_week"]
        constraints = [
            models.UniqueConstraint(fields=["tenant", "restaurant", "day_of_week"], name="uniq_hours_rest_day"),
        ]

    def __str__(self):
        return f"{self.restaurant.name} Day {self.day_of_week}"


class DeliveryZone(TenantScopedModel):
    """Module 7: Delivery Zones."""

    restaurant = models.ForeignKey(Restaurant, on_delete=models.CASCADE, related_name="delivery_zones")
    name = models.CharField(max_length=120)
    delivery_fee_pkr = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    min_order_pkr = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(fields=["tenant", "restaurant", "name"], name="uniq_zone_rest_name"),
        ]

    def __str__(self):
        return f"{self.name} (Fee PKR {self.delivery_fee_pkr})"
