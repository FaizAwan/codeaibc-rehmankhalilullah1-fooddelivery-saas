from django.urls import path
from catalog import views

urlpatterns = [
    path("restaurants/", views.restaurants_list_create, name="restaurants_list_create"),
    path("restaurants/<int:pk>/", views.restaurant_detail, name="restaurant_detail"),
    path("branches/", views.branches_list_create, name="branches_list_create"),
    path("branches/<int:pk>/", views.branch_detail, name="branch_detail"),
    path("menus/", views.menus_list_create, name="menus_list_create"),
    path("menus/<int:pk>/", views.menu_detail, name="menu_detail"),
    path("menu-items/", views.menu_items_list_create, name="menu_items_list_create"),
    path("menu-items/<int:pk>/", views.menu_item_detail, name="menu_item_detail"),
    path("addons/", views.addons_list_create, name="addons_list_create"),
    path("addons/<int:pk>/", views.addon_detail, name="addon_detail"),
    path("deals/", views.deals_list_create, name="deals_list_create"),
    path("deals/<int:pk>/", views.deal_detail, name="deal_detail"),
    path("opening-hours/", views.opening_hours_list_create, name="opening_hours_list_create"),
    path("opening-hours/<int:pk>/", views.opening_hour_detail, name="opening_hour_detail"),
    path("delivery-zones/", views.delivery_zones_list_create, name="delivery_zones_list_create"),
    path("delivery-zones/<int:pk>/", views.delivery_zone_detail, name="delivery_zone_detail"),
]
