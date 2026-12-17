from django.urls import path

from . import views

urlpatterns = [
    path("", views.service_list, name="grooming_services"),
    path("book/", views.booking_create, name="grooming_book"),
    path("my-bookings/", views.booking_list, name="grooming_bookings"),
    path("my-bookings/<str:pk>/cancel/", views.booking_cancel, name="grooming_cancel"),
    path("staff/bookings/", views.staff_bookings, name="staff_grooming"),
    path("staff/bookings/<str:pk>/status/", views.staff_booking_status, name="staff_grooming_status"),
    path("staff/services/", views.staff_services, name="staff_services"),
    path("staff/services/new/", views.service_edit, name="service_create"),
    path("staff/services/<str:pk>/edit/", views.service_edit, name="service_edit"),
    path("staff/services/<str:pk>/delete/", views.service_delete, name="service_delete"),
]
