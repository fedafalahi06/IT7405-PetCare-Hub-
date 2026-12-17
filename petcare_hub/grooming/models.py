"""
Grooming department models.

    GroomingService 1 ──< many GroomingBooking   (referenced)
    Pet             1 ──< many GroomingBooking   (referenced)
"""
from django.conf import settings
from django.db import models

from vet.models import Pet


class GroomingService(models.Model):
    name = models.CharField(max_length=80)
    description = models.TextField()
    price = models.DecimalField(max_digits=7, decimal_places=3)  # BHD uses 3 decimals
    duration_minutes = models.PositiveIntegerField()
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "grooming_services"
        ordering = ["price"]

    def __str__(self):
        return self.name


class GroomingBooking(models.Model):
    STATUS_CHOICES = [
        ("pending", "Pending"),
        ("confirmed", "Confirmed"),
        ("in_progress", "In progress"),
        ("completed", "Completed"),
        ("cancelled", "Cancelled"),
    ]

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="grooming_bookings"
    )
    pet = models.ForeignKey(Pet, on_delete=models.CASCADE, related_name="grooming_bookings")
    service = models.ForeignKey(GroomingService, on_delete=models.PROTECT, related_name="bookings")
    scheduled_at = models.DateTimeField()
    notes = models.CharField(max_length=200, blank=True)
    status = models.CharField(max_length=12, choices=STATUS_CHOICES, default="pending")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "grooming_bookings"
        ordering = ["scheduled_at"]

    def __str__(self):
        return f"{self.pet.name} - {self.service.name} ({self.status})"
