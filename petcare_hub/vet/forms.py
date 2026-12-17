from django import forms
from django.utils import timezone

from core.forms import BootstrapMixin

from .models import MedicalRecord, Pet, VetAppointment


class DateTimeInput(forms.DateTimeInput):
    input_type = "datetime-local"


class DateInput(forms.DateInput):
    input_type = "date"


class PetForm(BootstrapMixin, forms.ModelForm):
    class Meta:
        model = Pet
        fields = ["name", "species", "breed", "birth_date", "weight_kg", "allergies"]
        widgets = {"birth_date": DateInput()}
        help_texts = {"allergies": "Separate with commas, e.g. chicken, penicillin"}


class VetAppointmentForm(BootstrapMixin, forms.ModelForm):
    class Meta:
        model = VetAppointment
        fields = ["pet", "scheduled_at", "reason"]
        widgets = {"scheduled_at": DateTimeInput()}
        labels = {"scheduled_at": "Date and time"}

    def __init__(self, *args, owner=None, **kwargs):
        super().__init__(*args, **kwargs)
        # A customer can only book for THEIR OWN pets
        self.fields["pet"].queryset = Pet.objects.filter(owner=owner)

    def clean_scheduled_at(self):
        when = self.cleaned_data["scheduled_at"]
        if when <= timezone.now():
            raise forms.ValidationError("Please choose a date and time in the future.")
        if not 8 <= timezone.localtime(when).hour < 20:
            raise forms.ValidationError("The clinic is open from 8:00 to 20:00.")
        # Business rule: no double booking of the same slot
        clash = VetAppointment.objects.filter(
            scheduled_at=when, status__in=["pending", "confirmed"]
        )
        if self.instance.pk:
            clash = clash.exclude(pk=self.instance.pk)
        if clash.exists():
            raise forms.ValidationError("This time slot is already booked. Please pick another.")
        return when


class MedicalRecordForm(BootstrapMixin, forms.ModelForm):
    class Meta:
        model = MedicalRecord
        fields = ["visit_date", "vet_name", "diagnosis", "treatment", "medications", "follow_up_date"]
        widgets = {
            "visit_date": DateInput(),
            "follow_up_date": DateInput(),
            "treatment": forms.Textarea(attrs={"rows": 3}),
        }
        help_texts = {"medications": "Separate with commas"}
