"""
Core models: the pet OWNER (customer) profile.

Django's built-in User model stores the login (username, password, email).
OwnerProfile adds the extra customer details. The address is EMBEDDED inside
the profile document (it has no life of its own, so embedding is the natural
MongoDB choice).
"""
from django.conf import settings
from django.db import models
from django_mongodb_backend.fields import EmbeddedModelField
from django_mongodb_backend.models import EmbeddedModel


class Address(EmbeddedModel):
    """Embedded document - stored INSIDE another document, not in its own collection."""

    street = models.CharField(max_length=200, blank=True)
    city = models.CharField(max_length=100, blank=True)
    country = models.CharField(max_length=100, default="Bahrain")

    def __str__(self):
        return ", ".join(p for p in [self.street, self.city, self.country] if p)


class OwnerProfile(models.Model):
    """One-to-one with User (referenced). Address is embedded (one-to-one embedded)."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile"
    )
    phone = models.CharField(max_length=20, blank=True)
    address = EmbeddedModelField(Address, null=True, blank=True)
    joined_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "owners"

    def __str__(self):
        return f"{self.user.get_full_name() or self.user.username}"
