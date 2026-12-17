from django.contrib import admin

from .models import GroomingBooking, GroomingService


@admin.register(GroomingService)
class GroomingServiceAdmin(admin.ModelAdmin):
    list_display = ("name", "price", "duration_minutes", "is_active")
    list_editable = ("price", "is_active")


@admin.register(GroomingBooking)
class GroomingBookingAdmin(admin.ModelAdmin):
    list_display = ("pet", "service", "owner", "scheduled_at", "status")
    list_filter = ("status", "service")
    list_editable = ("status",)
