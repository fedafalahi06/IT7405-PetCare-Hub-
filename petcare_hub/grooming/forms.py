from django import forms
from django.utils import timezone

from core.forms import BootstrapMixin
from vet.forms import DateTimeInput
from vet.models import Pet

from .models import GroomingBooking, GroomingService


class GroomingBookingForm(BootstrapMixin, forms.ModelForm):
    class Meta:
        model = GroomingBooking
        fields = ["service", "pet", "scheduled_at", "notes"]
        widgets = {"scheduled_at": DateTimeInput()}
        labels = {"scheduled_at": "Date and time"}

    def __init__(self, *args, owner=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["pet"].queryset = Pet.objects.filter(owner=owner)
        self.fields["service"].queryset = GroomingService.objects.filter(is_active=True)

    def clean_scheduled_at(self):
        when = self.cleaned_data["scheduled_at"]
        if when <= timezone.now():
            raise forms.ValidationError("Please choose a date and time in the future.")
        return when


class GroomingServiceForm(BootstrapMixin, forms.ModelForm):
    class Meta:
        model = GroomingService
        fields = ["name", "description", "price", "duration_minutes", "is_active"]
        widgets = {"description": forms.Textarea(attrs={"rows": 3})}
