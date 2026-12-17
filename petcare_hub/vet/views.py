"""
Functionality 1 - Veterinary Services
  * customers register pets (create/read/update/delete)
  * customers book and cancel vet appointments
  * staff confirm / complete appointments and write medical records
"""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from core.views import staff_required

from .forms import MedicalRecordForm, PetForm, VetAppointmentForm
from .models import Pet, VetAppointment


# ---------- Pets (customer) ----------
@login_required
def pet_list(request):
    pets = Pet.objects.filter(owner=request.user)
    return render(request, "vet/pet_list.html", {"pets": pets})


@login_required
def pet_detail(request, pk):
    pet = get_object_or_404(Pet, pk=pk)
    if pet.owner != request.user and not request.user.is_staff:
        messages.error(request, "You can only view your own pets.")
        return redirect("pet_list")
    return render(request, "vet/pet_detail.html", {
        "pet": pet,
        "appointments": pet.appointments.order_by("-scheduled_at")[:20],  # latest 20
        "records": pet.medical_records.all(),
        "grooming": pet.grooming_bookings.select_related("service").order_by("-scheduled_at"),
    })


@login_required
def pet_create(request):
    form = PetForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        pet = form.save(commit=False)
        pet.owner = request.user
        pet.save()
        messages.success(request, f"{pet.name} was added to your pets.")
        return redirect("pet_list")
    return render(request, "vet/pet_form.html", {"form": form, "title": "Add a pet"})


@login_required
def pet_update(request, pk):
    pet = get_object_or_404(Pet, pk=pk, owner=request.user)
    form = PetForm(request.POST or None, instance=pet)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, f"{pet.name}'s profile was updated.")
        return redirect("pet_detail", pk=pet.pk)
    return render(request, "vet/pet_form.html", {"form": form, "title": f"Edit {pet.name}"})


@login_required
def pet_delete(request, pk):
    pet = get_object_or_404(Pet, pk=pk, owner=request.user)
    if request.method == "POST":
        name = pet.name
        pet.delete()
        messages.warning(request, f"{name} was removed.")
        return redirect("pet_list")
    return render(request, "core/confirm_delete.html", {
        "object": pet, "cancel_url": "pet_list",
        "message": "This also deletes the pet's appointments and medical records.",
    })


# ---------- Appointments (customer) ----------
@login_required
def appointment_book(request):
    if not Pet.objects.filter(owner=request.user).exists():
        messages.info(request, "Please add a pet before booking an appointment.")
        return redirect("pet_create")
    form = VetAppointmentForm(request.POST or None, owner=request.user,
                              initial={"pet": request.GET.get("pet")})
    if request.method == "POST" and form.is_valid():
        appt = form.save(commit=False)
        appt.owner = request.user
        appt.save()
        messages.success(request, "Appointment requested! The clinic will confirm it shortly.")
        return redirect("appointment_list")
    return render(request, "vet/appointment_form.html", {"form": form})


@login_required
def appointment_list(request):
    appts = VetAppointment.objects.filter(owner=request.user).select_related("pet").order_by("-scheduled_at")
    # Paginate: 15 per page so long histories stay readable and fast
    page = Paginator(appts, 15).get_page(request.GET.get("page"))
    return render(request, "vet/appointment_list.html", {"appointments": page, "page_obj": page})


@login_required
@require_POST
def appointment_cancel(request, pk):
    appt = get_object_or_404(VetAppointment, pk=pk, owner=request.user)
    if appt.status in ("pending", "confirmed"):
        appt.status = "cancelled"
        appt.save(update_fields=["status"])
        messages.warning(request, "Your appointment was cancelled.")
    else:
        messages.error(request, "This appointment can no longer be cancelled.")
    return redirect("appointment_list")


# ---------- Staff ----------
@staff_required
def staff_appointments(request):
    status = request.GET.get("status", "")
    when = request.GET.get("when", "upcoming")  # upcoming | past | all
    appts = VetAppointment.objects.select_related("pet", "owner")
    start_of_today = timezone.localtime().replace(hour=0, minute=0, second=0, microsecond=0)
    if when == "upcoming":
        appts = appts.filter(scheduled_at__gte=start_of_today).order_by("scheduled_at")
    elif when == "past":
        appts = appts.filter(scheduled_at__lt=start_of_today).order_by("-scheduled_at")
    else:
        when = "all"
        appts = appts.order_by("-scheduled_at")
    if status:
        appts = appts.filter(status=status)
    page = Paginator(appts, 20).get_page(request.GET.get("page"))
    return render(request, "vet/staff_appointments.html", {
        "appointments": page, "page_obj": page, "status": status, "when": when,
        "statuses": VetAppointment.STATUS_CHOICES,
        "whens": [("upcoming", "Upcoming"), ("past", "Past"), ("all", "All dates")],
    })


@staff_required
@require_POST
def staff_appointment_status(request, pk):
    appt = get_object_or_404(VetAppointment, pk=pk)
    new_status = request.POST.get("status")
    if new_status in dict(VetAppointment.STATUS_CHOICES):
        appt.status = new_status
        appt.save(update_fields=["status"])
        messages.success(request, f"Appointment for {appt.pet.name} is now {appt.get_status_display()}.")
    return redirect(request.POST.get("next") or "staff_appointments")


@staff_required
def medical_record_create(request, pet_pk):
    pet = get_object_or_404(Pet, pk=pet_pk)
    appt_id = request.GET.get("appointment") or request.POST.get("appointment")
    appt = VetAppointment.objects.filter(pk=appt_id, pet=pet).first() if appt_id else None
    initial = {"vet_name": request.user.get_full_name() or request.user.username}
    if appt:
        initial["visit_date"] = appt.scheduled_at.date()
    form = MedicalRecordForm(request.POST or None, initial=initial)
    if request.method == "POST" and form.is_valid():
        record = form.save(commit=False)
        record.pet = pet
        record.appointment = appt
        record.save()
        if appt and appt.status != "completed":
            appt.status = "completed"
            appt.save(update_fields=["status"])
        messages.success(request, f"Medical record saved for {pet.name}.")
        return redirect("pet_detail", pk=pet.pk)
    return render(request, "vet/medical_record_form.html", {"form": form, "pet": pet, "appointment": appt})
