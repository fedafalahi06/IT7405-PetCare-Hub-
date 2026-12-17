from django.urls import path

from . import views

urlpatterns = [
    path("", views.product_list, name="product_list"),
    path("product/<str:pk>/", views.product_detail, name="product_detail"),
    path("cart/", views.cart_view, name="cart"),
    path("cart/add/<str:pk>/", views.cart_add, name="cart_add"),
    path("cart/update/<str:pk>/", views.cart_update, name="cart_update"),
    path("checkout/", views.checkout, name="checkout"),
    path("orders/", views.order_list, name="order_list"),
    path("orders/<str:pk>/", views.order_detail, name="order_detail"),
    path("orders/<str:pk>/cancel/", views.order_cancel, name="order_cancel"),
    path("staff/products/", views.staff_products, name="staff_products"),
    path("staff/products/new/", views.product_edit, name="product_create"),
    path("staff/products/<str:pk>/edit/", views.product_edit, name="product_edit"),
    path("staff/products/<str:pk>/delete/", views.product_delete, name="product_delete"),
    path("staff/orders/", views.staff_orders, name="staff_orders"),
    path("staff/orders/<str:pk>/status/", views.staff_order_status, name="staff_order_status"),
]
