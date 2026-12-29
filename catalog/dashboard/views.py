from functools import wraps

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST

from accounts.models import User
from catalog.models import Category, Product
from orders.models import Order
from notifications.models import Notification
from .forms import AdminProductForm, AdminRegistrationForm, AdminCategoryForm


def home(request):
    categories = Category.objects.filter(is_active=True).order_by("name")
    products = Product.objects.filter(
        is_active=True, category__is_active=True
    ).select_related("category").order_by("-created_at")
    featured_products = products.filter(is_featured=True)
    if not featured_products.exists():
        featured_products = products[:8]
    return render(request, "home.html", {
        "categories": categories,
        "products": products,
        "featured_products": featured_products,
    })


def admin_login(request):
    if request.user.is_authenticated and request.user.is_staff:
        return redirect("admin_dashboard")
    form = AuthenticationForm(request, data=request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.get_user()
        if user.is_staff and user.is_active:
            login(request, user)
            return redirect("admin_dashboard")
        form.add_error(None, "This account is not authorized for the administrator workspace.")
    return render(request, "dashboard/admin_login.html", {"form": form})


def admin_register(request):
    current_admin = request.user.is_authenticated and request.user.is_staff
    form = AdminRegistrationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        if not current_admin:
            login(request, user)
            destination = "admin_dashboard"
        else:
            destination = "manage_admins"
        messages.success(request, f"Administrator account {user.username} created successfully.")
        return redirect(destination)
    return render(request, "dashboard/admin_register.html", {"form": form})


def admin_required(view):
    @wraps(view)
    @login_required(login_url="admin_login")
    def wrapped(request, *args, **kwargs):
        if not request.user.is_staff or not request.user.is_active:
            messages.error(request, "Administrator access is required.")
            return redirect("admin_login")
        return view(request, *args, **kwargs)
    return wrapped


@admin_required
def admin_logout(request):
    if request.method == "POST":
        logout(request)
    return redirect("home")


@admin_required
def admin_dashboard(request):
    notifications = Notification.objects.filter(recipient=request.user)
    recent_orders = Order.objects.select_related("customer").order_by("-created_at")[:10]
    return render(request, "dashboard/admin_dashboard.html", {
        "customer_count": User.objects.filter(role=User.Role.CUSTOMER, is_staff=False).count(),
        "admin_count": User.objects.filter(is_staff=True, is_active=True).count(),
        "product_count": Product.objects.count(),
        "active_product_count": Product.objects.filter(is_active=True).count(),
        "order_count": Order.objects.count(),
        "unread_notifications": notifications.filter(is_read=False).count(),
        "notifications": notifications[:8],
        "recent_activity": recent_orders,
    })


@admin_required
def manage_admins(request):
    admins = User.objects.filter(is_staff=True).order_by("-date_joined")
    return render(request, "dashboard/manage_admins.html", {"admins": admins})


@admin_required
def admin_notifications(request):
    notifications = Notification.objects.filter(recipient=request.user)
    return render(request, "dashboard/notifications.html", {"notifications": notifications})


@admin_required
@require_POST
def mark_notification_read(request, notification_id):
    notification = get_object_or_404(
        Notification, pk=notification_id, recipient=request.user
    )
    notification.is_read = True
    notification.save(update_fields=["is_read"])
    return redirect(request.POST.get("next") or "admin_notifications")


@admin_required
def manage_categories(request):
    categories = Category.objects.all().order_by("name")
    return render(request, "dashboard/manage_categories.html", {"categories": categories})


@admin_required
def admin_category_add(request):
    form = AdminCategoryForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        category = form.save()
        messages.success(request, f"{category.name} category created.")
        return redirect("manage_categories")
    return render(request, "dashboard/category_form.html", {"form": form, "page_title": "Add category"})


@admin_required
def admin_category_edit(request, category_id):
    category = get_object_or_404(Category, pk=category_id)
    form = AdminCategoryForm(request.POST or None, request.FILES or None, instance=category)
    if request.method == "POST" and form.is_valid():
        category = form.save()
        messages.success(request, f"{category.name} category updated.")
        return redirect("manage_categories")
    return render(request, "dashboard/category_form.html", {"form": form, "page_title": "Edit category", "category": category})


@admin_required
@require_POST
def admin_category_delete(request, category_id):
    category = get_object_or_404(Category, pk=category_id)
    try:
        name = category.name
        category.delete()
        messages.success(request, f"{name} category deleted.")
    except Exception:
        messages.error(request, "This category is used by products and cannot be deleted. Deactivate it instead.")
    return redirect("manage_categories")


@admin_required
def manage_products(request):
    products = Product.objects.select_related("category").order_by("-created_at")
    return render(request, "dashboard/manage_products.html", {"products": products})


@admin_required
def admin_product_add(request):
    form = AdminProductForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        product = form.save()
        messages.success(request, f"{product.name} added successfully.")
        return redirect("manage_products")
    return render(request, "dashboard/product_form.html", {
        "form": form, "page_title": "Add product"
    })


@admin_required
def admin_product_edit(request, product_id):
    product = get_object_or_404(Product, pk=product_id)
    form = AdminProductForm(request.POST or None, request.FILES or None, instance=product)
    if request.method == "POST" and form.is_valid():
        product = form.save()
        messages.success(request, f"{product.name} updated successfully.")
        return redirect("manage_products")
    return render(request, "dashboard/product_form.html", {
        "form": form, "page_title": "Edit product", "product": product
    })


@admin_required
@require_POST
def admin_product_delete(request, product_id):
    product = get_object_or_404(Product, pk=product_id)
    name = product.name
    product.delete()
    messages.success(request, f"{name} deleted successfully.")
    return redirect("manage_products")


@admin_required
def manage_orders(request):
    orders = Order.objects.select_related("customer").prefetch_related("items").order_by("-created_at")
    return render(request, "dashboard/manage_orders.html", {
        "orders": orders,
        "status_choices": Order.Status.choices,
        "payment_status_choices": [
            ("pending", "Pending"),
            ("cod_due", "COD due"),
            ("paid", "Paid"),
            ("failed", "Failed"),
            ("refunded", "Refunded"),
        ],
    })


@admin_required
@require_POST
def update_order_status(request, order_id):
    order = get_object_or_404(Order, pk=order_id)
    status = request.POST.get("status")
    if status in Order.Status.values:
        order.status = status
        order.save(update_fields=["status", "updated_at"])
        messages.success(request, f"Order #{order.pk} status updated.")
        Notification.objects.create(
            recipient=order.customer,
            title=f"Order #{order.pk} update",
            message=f"Your order status is now {order.get_status_display()}.",
            target_url=f"/orders/{order.pk}/",
        )
    else:
        messages.error(request, "Please choose a valid order status.")
    return redirect("manage_orders")


@admin_required
@require_POST
def update_payment_status(request, order_id):
    order = get_object_or_404(Order, pk=order_id)
    allowed = {"pending", "cod_due", "paid", "failed", "refunded"}
    payment_status = request.POST.get("payment_status")
    if payment_status in allowed:
        order.payment_status = payment_status
        order.save(update_fields=["payment_status", "updated_at"])
        messages.success(request, f"Payment status for order #{order.pk} updated.")
    else:
        messages.error(request, "Please choose a valid payment status.")
    return redirect("manage_orders")


@admin_required
def manage_customers(request):
    customers = User.objects.filter(
        role=User.Role.CUSTOMER, is_staff=False
    ).order_by("-date_joined")
    return render(request, "dashboard/manage_customers.html", {"customers": customers})
