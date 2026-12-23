from django.urls import path
from delivery import views

urlpatterns = [
    path("riders/", views.riders_list_create, name="riders_list_create"),
    path("riders/<int:pk>/", views.rider_detail, name="rider_detail"),
    path("rider-assignments/", views.rider_assignments_list_create, name="rider_assignments_list_create"),
    path("live-tracking/", views.live_tracking_list_create, name="live_tracking_list_create"),
]
