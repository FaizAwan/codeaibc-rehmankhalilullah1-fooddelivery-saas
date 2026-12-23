from django.urls import path
from finance import views

urlpatterns = [
    path("payments/", views.payments_list_create, name="payments_list_create"),
    path("payments/<int:pk>/approve/", views.payment_approve, name="payment_approve"),
    path("payments/<int:pk>/reverse/", views.payment_reverse, name="payment_reverse"),
    path("refunds/", views.refunds_list_create, name="refunds_list_create"),
    path("refunds/<int:pk>/reverse/", views.refund_reverse, name="refund_reverse"),
    path("settlements/", views.settlements_list_create, name="settlements_list_create"),
    path("settlements/<int:pk>/reverse/", views.settlement_reverse, name="settlement_reverse"),
    path("dashboard/", views.dashboard_summary, name="dashboard_summary"),
]
