from django.urls import path
from tenants import views

urlpatterns = [
    path("plans/", views.plans_list_create, name="plans_list_create"),
    path("plans/<int:pk>/", views.plan_detail, name="plan_detail"),
    path("tenants/signup/", views.tenant_signup_view, name="tenant_signup"),
    path("tenants/", views.tenants_list_create, name="tenants_list_create"),
    path("tenants/<int:pk>/", views.tenant_detail, name="tenant_detail"),
    path("subscriptions/", views.subscriptions_list, name="subscriptions_list"),
    path("subscriptions/<int:pk>/cancel/", views.subscription_cancel, name="subscription_cancel"),
    path("subscription-payments/", views.subscription_payments_list_create, name="subscription_payments_list_create"),
    path("subscription-payments/<int:pk>/approve/", views.subscription_payment_approve, name="subscription_payment_approve"),
    path("subscription-payments/<int:pk>/reverse/", views.subscription_payment_reverse, name="subscription_payment_reverse"),
    path("subscription-payments/callback/", views.subscription_payment_callback, name="subscription_payment_callback"),
]
