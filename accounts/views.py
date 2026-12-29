from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm
from django.shortcuts import render, redirect
from django.views.decorators.http import require_POST
from .forms import CustomerRegistrationForm, ProfileForm
from .models import User

def register(request):
    if request.user.is_authenticated:
        return redirect("admin_dashboard" if request.user.is_staff else "home")
    form = CustomerRegistrationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save(); login(request, user)
        messages.success(request, "Your customer account has been created.")
        return redirect("home")
    return render(request, "accounts/register.html", {"form": form})

def customer_login(request):
    if request.user.is_authenticated:
        return redirect("admin_dashboard" if request.user.is_staff else "home")
    form = AuthenticationForm(request, data=request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.get_user()
        if user.role != User.Role.CUSTOMER or user.is_staff:
            form.add_error(None, "Please use the correct portal for this account.")
        else:
            login(request, user); return redirect(request.GET.get("next") or "home")
    return render(request, "accounts/login.html", {"form": form})

@login_required
def profile(request):
    if request.user.is_staff or request.user.role != User.Role.CUSTOMER:
        return redirect("admin_dashboard" if request.user.is_staff else "home")
    form = ProfileForm(request.POST or None, instance=request.user)
    if request.method == "POST" and form.is_valid():
        form.save(); messages.success(request, "Profile updated."); return redirect("profile")
    return render(request, "accounts/profile.html", {"form": form})

@require_POST
def customer_logout(request):
    logout(request); messages.success(request, "You have been logged out.")
    return redirect("home")
