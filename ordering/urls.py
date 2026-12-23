from django.urls import path
from ordering import views

urlpatterns = [
    path("customers/", views.customers_list_create, name="customers_list_create"),
    path("customers/<int:pk>/", views.customer_detail, name="customer_detail"),
    path("addresses/", views.addresses_list_create, name="addresses_list_create"),
    path("addresses/<int:pk>/", views.address_detail, name="address_detail"),
    path("coupons/", views.coupons_list_create, name="coupons_list_create"),
    path("coupons/<int:pk>/", views.coupon_detail, name="coupon_detail"),
    path("cart/", views.cart_view, name="cart_view"),
    path("orders/", views.orders_list_create, name="orders_list_create"),
    path("orders/<int:pk>/", views.order_detail, name="order_detail"),
    path("orders/<int:pk>/advance/", views.order_advance_status, name="order_advance_status"),
    path("orders/<int:pk>/cancel/", views.order_cancel, name="order_cancel"),
    path("kitchen-queue/", views.kitchen_queue_list, name="kitchen_queue_list"),
    path("kitchen-queue/<int:pk>/", views.kitchen_queue_update, name="kitchen_queue_update"),
    path("reviews/", views.reviews_list_create, name="reviews_list_create"),
]
