"""
Functionality 2 - Pet Grooming
  * anyone can browse grooming services
  * customers book and cancel grooming sessions
  * staff manage services and move bookings through their statuses
"""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from core.views import staff_required
from vet.models import Pet

from .forms import GroomingBookingForm, GroomingServiceForm
from .models import GroomingBooking, GroomingService


def service_list(request):
    services = GroomingService.objects.filter(is_active=True)
    return render(request, "grooming/service_list.html", {"services": services})


@login_required
def booking_create(request):
    if not Pet.objects.filter(owner=request.user).exists():
        messages.info(request, "Please add a pet before booking grooming.")
        return redirect("pet_create")
    form = GroomingBookingForm(request.POST or None, owner=request.user,
                               initial={"service": request.GET.get("service")})
    if request.method == "POST" and form.is_valid():
        booking = form.save(commit=False)
        booking.owner = request.user
        booking.save()
        messages.success(request, f"{booking.service.name} booked for {booking.pet.name}!")
        return redirect("grooming_bookings")
    return render(request, "grooming/booking_form.html", {"form": form})


@login_required
def booking_list(request):
    bookings = (GroomingBooking.objects.filter(owner=request.user)
                .select_related("pet", "service").order_by("-scheduled_at"))
    return render(request, "grooming/booking_list.html", {"bookings": bookings})


@login_required
@require_POST
def booking_cancel(request, pk):
    booking = get_object_or_404(GroomingBooking, pk=pk, owner=request.user)
    if booking.status in ("pending", "confirmed"):
        booking.status = "cancelled"
        booking.save(update_fields=["status"])
        messages.warning(request, "Grooming booking cancelled.")
    else:
        messages.error(request, "This booking can no longer be cancelled.")
    return redirect("grooming_bookings")


# ---------- Staff ----------
@staff_required
def staff_bookings(request):
    status = request.GET.get("status", "")
    bookings = GroomingBooking.objects.select_related("pet", "service", "owner").order_by("scheduled_at")
    if status:
        bookings = bookings.filter(status=status)
    return render(request, "grooming/staff_bookings.html", {
        "bookings": bookings, "status": status, "statuses": GroomingBooking.STATUS_CHOICES,
    })


@staff_required
@require_POST
def staff_booking_status(request, pk):
    booking = get_object_or_404(GroomingBooking, pk=pk)
    new_status = request.POST.get("status")
    if new_status in dict(GroomingBooking.STATUS_CHOICES):
        booking.status = new_status
        booking.save(update_fields=["status"])
        messages.success(request, f"Booking for {booking.pet.name} is now {booking.get_status_display()}.")
    return redirect(request.POST.get("next") or "staff_grooming")


@staff_required
def staff_services(request):
    return render(request, "grooming/staff_services.html",
                  {"services": GroomingService.objects.all()})


@staff_required
def service_edit(request, pk=None):
    service = get_object_or_404(GroomingService, pk=pk) if pk else None
    form = GroomingServiceForm(request.POST or None, instance=service)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Grooming service saved.")
        return redirect("staff_services")
    return render(request, "core/simple_form.html", {
        "form": form, "title": f"Edit {service.name}" if service else "New grooming service",
        "cancel_url": "staff_services",
    })


@staff_required
def service_delete(request, pk):
    service = get_object_or_404(GroomingService, pk=pk)
    if request.method == "POST":
        if service.bookings.exists():
            service.is_active = False
            service.save(update_fields=["is_active"])
            messages.warning(request, f"{service.name} has bookings, so it was deactivated instead of deleted.")
        else:
            service.delete()
            messages.warning(request, "Service deleted.")
        return redirect("staff_services")
    return render(request, "core/confirm_delete.html", {"object": service, "cancel_url": "staff_services"})
