from django.contrib import admin

from .models import OwnerProfile

admin.site.site_header = "PetCare Hub Administration"
admin.site.site_title = "PetCare Hub Admin"
admin.site.index_title = "Clinic, grooming & shop management"


@admin.register(OwnerProfile)
class OwnerProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "phone", "address", "joined_at")
    search_fields = ("user__username", "user__email", "phone")
