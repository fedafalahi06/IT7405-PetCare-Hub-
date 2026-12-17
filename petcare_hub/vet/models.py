"""
Veterinary department models.

Relationships (all REFERENCED with ObjectIds, because these documents are
created and queried on their own):
    User (owner) 1 ──< many Pet
    Pet          1 ──< many VetAppointment
    Pet          1 ──< many MedicalRecord
"""
from django.conf import settings
from django.db import models
from django_mongodb_backend.fields import ArrayField


class Pet(models.Model):
    SPECIES_CHOICES = [
        ("dog", "Dog"),
        ("cat", "Cat"),
        ("bird", "Bird"),
        ("rabbit", "Rabbit"),
        ("other", "Other"),
    ]

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="pets"
    )
    name = models.CharField(max_length=60)
    species = models.CharField(max_length=10, choices=SPECIES_CHOICES)
    breed = models.CharField(max_length=60, blank=True)
    birth_date = models.DateField(null=True, blank=True)
    weight_kg = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    # ArrayField -> stored as a MongoDB array of strings, e.g. ["chicken", "penicillin"]
    allergies = ArrayField(models.CharField(max_length=50), blank=True, default=list)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "pets"
        ordering = ["name"]

    def __str__(self):
        return f"{self.name} ({self.get_species_display()})"


class VetAppointment(models.Model):
    STATUS_CHOICES = [
        ("pending", "Pending"),
        ("confirmed", "Confirmed"),
        ("completed", "Completed"),
        ("cancelled", "Cancelled"),
    ]

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="vet_appointments"
    )
    pet = models.ForeignKey(Pet, on_delete=models.CASCADE, related_name="appointments")
    scheduled_at = models.DateTimeField()
    reason = models.CharField(max_length=200)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default="pending")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "appointments"
        ordering = ["scheduled_at"]
        # Compound index used by the staff dashboard query:
        #   find({status: "pending"}).sort({scheduled_at: 1})
        indexes = [
            models.Index(fields=["status", "scheduled_at"], name="appt_status_date_idx"),
            # Pet profile page: find({pet_id: X}).sort({scheduled_at: -1}).limit(20)
            models.Index(fields=["pet", "-scheduled_at"], name="appt_pet_date_idx"),
        ]

    def __str__(self):
        return f"{self.pet.name} - {self.scheduled_at:%d %b %Y %H:%M} ({self.status})"


class MedicalRecord(models.Model):
    pet = models.ForeignKey(Pet, on_delete=models.CASCADE, related_name="medical_records")
    appointment = models.ForeignKey(
        VetAppointment, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="medical_records",
    )
    visit_date = models.DateField()
    vet_name = models.CharField(max_length=80)
    diagnosis = models.CharField(max_length=200)
    treatment = models.TextField()
    # Array of strings - e.g. ["Amoxicillin 250mg", "Ear drops"]
    medications = ArrayField(models.CharField(max_length=100), blank=True, default=list)
    follow_up_date = models.DateField(null=True, blank=True)

    class Meta:
        db_table = "medical_records"
        ordering = ["-visit_date"]

    def __str__(self):
        return f"{self.pet.name}: {self.diagnosis} ({self.visit_date})"
