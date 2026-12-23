from django.db import models
from core.models import TenantScopedModel, User


class Rider(TenantScopedModel):
    """Module 13: Riders."""

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="rider_profile")
    full_name = models.CharField(max_length=150)
    phone = models.CharField(max_length=20, blank=True)
    vehicle_type = models.CharField(max_length=50, default="Bike")
    vehicle_number = models.CharField(max_length=40, blank=True)
    is_available = models.BooleanField(default=True, db_index=True)

    class Meta:
        ordering = ["full_name"]

    def __str__(self):
        return f"{self.full_name} ({self.vehicle_type})"


class RiderAssignment(TenantScopedModel):
    """Module 14: Rider Assignment."""

    STATUS_ASSIGNED = "assigned"
    STATUS_ACCEPTED = "accepted"
    STATUS_COMPLETED = "completed"
    STATUS_CHOICES = [
        (STATUS_ASSIGNED, "Assigned"),
        (STATUS_ACCEPTED, "Accepted"),
        (STATUS_COMPLETED, "Completed"),
    ]

    order = models.OneToOneField("ordering.Order", on_delete=models.CASCADE, related_name="rider_assignment")
    rider = models.ForeignKey(Rider, on_delete=models.PROTECT, related_name="assignments")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_ASSIGNED, db_index=True)

    class Meta:
        ordering = ["-created_at"]


class LiveTracking(TenantScopedModel):
    """Module 15: Live Tracking."""

    order = models.ForeignKey("ordering.Order", on_delete=models.CASCADE, related_name="tracking_points")
    rider = models.ForeignKey(Rider, on_delete=models.CASCADE, related_name="tracking_points")
    latitude = models.DecimalField(max_digits=9, decimal_places=6)
    longitude = models.DecimalField(max_digits=9, decimal_places=6)
    status_note = models.CharField(max_length=150, blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["tenant", "order", "created_at"])]
