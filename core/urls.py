from django.urls import path
from core import views

urlpatterns = [
    path("health/", views.health_view, name="health"),
    path("auth/me/", views.auth_me_view, name="auth_me"),
    path("auth/login/", views.auth_login_view, name="auth_login"),
    path("auth/logout/", views.auth_logout_view, name="auth_logout"),
    path("auth/register-customer/", views.register_customer_view, name="register_customer"),
    path("users/", views.users_list_create, name="users_list_create"),
    path("users/<int:pk>/", views.user_detail, name="user_detail"),
    path("settings/", views.settings_list_create, name="settings_list_create"),
    path("settings/<int:pk>/", views.setting_detail, name="setting_detail"),
    path("notifications/", views.notifications_list_create, name="notifications_list_create"),
    path("notifications/<int:pk>/read/", views.notification_mark_read, name="notification_mark_read"),
    path("audit-logs/", views.audit_logs_list, name="audit_logs_list"),
    path("contact-messages/", views.contact_messages_list_create, name="contact_messages_list_create"),
    path("contact-messages/<int:pk>/", views.contact_message_detail, name="contact_message_detail"),
]
