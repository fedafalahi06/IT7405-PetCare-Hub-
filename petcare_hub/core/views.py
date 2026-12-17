from datetime import timedelta

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required, user_passes_test
from django.shortcuts import redirect, render
from django.utils import timezone

from grooming.models import GroomingBooking, GroomingService
from shop.models import Order, Product
from vet.models import Pet, VetAppointment

from .forms import ProfileForm, SignUpForm
from .models import Address, OwnerProfile

staff_required = user_passes_test(lambda u: u.is_active and u.is_staff, login_url="login")


def home(request):
    context = {
        "services": GroomingService.objects.filter(is_active=True)[:3],
        "products": Product.objects.filter(is_active=True, stock__gt=0).order_by("-stock")[:4],
    }
    return render(request, "core/home.html", context)


def signup(request):
    if request.method == "POST":
        form = SignUpForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.first_name = form.cleaned_data["first_name"]
            user.last_name = form.cleaned_data["last_name"]
            user.email = form.cleaned_data["email"]
            user.save()
            OwnerProfile.objects.create(
                user=user,
                phone=form.cleaned_data["phone"],
                address=Address(street=form.cleaned_data["street"], city=form.cleaned_data["city"]),
            )
            login(request, user)
            messages.success(request, f"Welcome to PetCare Hub, {user.first_name}! Start by adding your first pet.")
            return redirect("pet_create")
    else:
        form = SignUpForm()
    return render(request, "registration/signup.html", {"form": form})


@login_required
def profile(request):
    profile, _ = OwnerProfile.objects.get_or_create(user=request.user)
    addr = profile.address or Address()
    if request.method == "POST":
        form = ProfileForm(request.POST)
        if form.is_valid():
            cd = form.cleaned_data
            request.user.first_name, request.user.last_name, request.user.email = (
                cd["first_name"], cd["last_name"], cd["email"])
            request.user.save()
            profile.phone = cd["phone"]
            profile.address = Address(street=cd["street"], city=cd["city"], country=cd["country"])
            profile.save()
            messages.success(request, "Your profile was updated.")
            return redirect("profile")
    else:
        form = ProfileForm(initial={
            "first_name": request.user.first_name, "last_name": request.user.last_name,
            "email": request.user.email, "phone": profile.phone,
            "street": addr.street, "city": addr.city, "country": addr.country,
        })
    return render(request, "core/profile.html", {"form": form})


@login_required
def dashboard(request):
    """Customers see their own summary; staff are sent to the staff dashboard."""
    if request.user.is_staff:
        return redirect("staff_dashboard")
    now = timezone.now()
    user = request.user
    context = {
        "pets": Pet.objects.filter(owner=user),
        "upcoming_vet": VetAppointment.objects.filter(
            owner=user, scheduled_at__gte=now, status__in=["pending", "confirmed"]
        ).select_related("pet")[:5],
        "upcoming_grooming": GroomingBooking.objects.filter(
            owner=user, scheduled_at__gte=now, status__in=["pending", "confirmed"]
        ).select_related("pet", "service")[:5],
        "recent_orders": Order.objects.filter(customer=user)[:3],
    }
    return render(request, "core/dashboard.html", context)


@staff_required
def staff_dashboard(request):
    now = timezone.now()
    # Start/end of today in local time (a range query works well with MongoDB indexes)
    day_start = timezone.localtime(now).replace(hour=0, minute=0, second=0, microsecond=0)
    day_end = day_start + timedelta(days=1)
    context = {
        "pending_vet": VetAppointment.objects.filter(status="pending").select_related("pet", "owner")[:8],
        "pending_grooming": GroomingBooking.objects.filter(status="pending").select_related("pet", "service")[:8],
        "open_orders": Order.objects.filter(status__in=["placed", "processing"]).select_related("customer")[:8],
        "low_stock": Product.objects.filter(stock__lt=5, is_active=True),
        "counts": {
            "pets": Pet.objects.count(),
            "today_vet": VetAppointment.objects.filter(scheduled_at__gte=day_start, scheduled_at__lt=day_end).count(),
            "upcoming_grooming": GroomingBooking.objects.filter(scheduled_at__gte=now).count(),
            "orders": Order.objects.count(),
        },
    }
    return render(request, "core/staff_dashboard.html", context)
