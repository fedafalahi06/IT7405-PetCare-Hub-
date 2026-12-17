"""Main URL configuration - each department has its own urls.py."""
from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import include, path

from core import views as core_views

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", core_views.home, name="home"),
    path("signup/", core_views.signup, name="signup"),
    path("login/", auth_views.LoginView.as_view(), name="login"),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("profile/", core_views.profile, name="profile"),
    path("dashboard/", core_views.dashboard, name="dashboard"),
    path("staff/", core_views.staff_dashboard, name="staff_dashboard"),
    path("vet/", include("vet.urls")),
    path("grooming/", include("grooming.urls")),
    path("shop/", include("shop.urls")),
]
