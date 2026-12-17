from django.urls import path

from . import views

urlpatterns = [
    path("pets/", views.pet_list, name="pet_list"),
    path("pets/new/", views.pet_create, name="pet_create"),
    path("pets/<str:pk>/", views.pet_detail, name="pet_detail"),
    path("pets/<str:pk>/edit/", views.pet_update, name="pet_update"),
    path("pets/<str:pk>/delete/", views.pet_delete, name="pet_delete"),
    path("appointments/", views.appointment_list, name="appointment_list"),
    path("appointments/book/", views.appointment_book, name="appointment_book"),
    path("appointments/<str:pk>/cancel/", views.appointment_cancel, name="appointment_cancel"),
    path("staff/appointments/", views.staff_appointments, name="staff_appointments"),
    path("staff/appointments/<str:pk>/status/", views.staff_appointment_status, name="staff_appointment_status"),
    path("staff/pets/<str:pet_pk>/records/new/", views.medical_record_create, name="medical_record_create"),
]
