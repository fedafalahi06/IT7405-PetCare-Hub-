from django.contrib import admin

from .models import MedicalRecord, Pet, VetAppointment


@admin.register(Pet)
class PetAdmin(admin.ModelAdmin):
    list_display = ("name", "species", "breed", "owner", "weight_kg", "created_at")
    list_filter = ("species",)
    search_fields = ("name", "breed", "owner__username")


@admin.register(VetAppointment)
class VetAppointmentAdmin(admin.ModelAdmin):
    list_display = ("pet", "owner", "scheduled_at", "reason", "status")
    list_filter = ("status",)
    list_editable = ("status",)
    search_fields = ("pet__name", "reason")
    date_hierarchy = "scheduled_at"


@admin.register(MedicalRecord)
class MedicalRecordAdmin(admin.ModelAdmin):
    list_display = ("pet", "visit_date", "vet_name", "diagnosis", "follow_up_date")
    search_fields = ("pet__name", "diagnosis")
