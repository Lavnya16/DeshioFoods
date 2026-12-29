
from functools import wraps

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import render, redirect, get_object_or_404
from django.conf import settings
from django.views.decorators.http import require_POST

from accounts.models import User
from catalog.models import Category, Product
from orders.models import Order

from .forms import (AdminProductForm, ProductVariantFormSet, CategoryForm, AdminRegistrationForm)
from notifications.models import Notification
from payments.models import Payment


# --------------------------------------------------
# HOME PAGE
# --------------------------------------------------

def home(request):
    categories = Category.objects.filter(
        is_active=True
    ).order_by("name")

    products = Product.objects.filter(
        is_active=True,
        category__is_active=True
    ).select_related("category").order_by("-created_at")

    featured_products = products.filter(is_featured=True)

    return render(request, "home.html", {
        "categories": categories,
        "products": products,
        "featured_products": featured_products,
    })


# --------------------------------------------------
# ADMIN LOGIN
# --------------------------------------------------

def admin_login(request):

    if request.user.is_authenticated and request.user.is_staff:
        return redirect("admin_dashboard")

    form = AuthenticationForm(
        request,
        data=request.POST or None
    )

    if request.method == "POST" and form.is_valid():

        user = form.get_user()

        if user.is_staff and user.is_active:
            login(request, user)
            return redirect("admin_dashboard")

        form.add_error(
            None,
            "This account does not have administrator access. "
            "Please use the Buyer login."
        )

    return render(
        request,
        "dashboard/admin_login.html",
        {"form": form}
    )


# --------------------------------------------------
# ADMIN ACCESS PROTECTION
# --------------------------------------------------

def admin_required(view):

    @wraps(view)
    @login_required(login_url="admin_login")
    def wrapped(request, *args, **kwargs):

        if not request.user.is_staff or not request.user.is_active:
            messages.error(
                request,
                "Administrator access is required."
            )
            return redirect("admin_login")

        return view(request, *args, **kwargs)

    return wrapped


# --------------------------------------------------
# ADMIN DASHBOARD
# --------------------------------------------------

@admin_required
def admin_dashboard(request):

    return render(
        request,
        "dashboard/admin_dashboard.html",
        {
            "admin_count": User.objects.filter(is_staff=True, is_active=True).count(),
            "unread_notifications": Notification.objects.filter(recipient=request.user, is_read=False).count(),
            "customer_count": User.objects.filter(
                role=User.Role.CUSTOMER
            ).count(),

            "product_count": Product.objects.count(),

            "active_product_count": Product.objects.filter(
                is_active=True
            ).count(),

            "order_count": Order.objects.count(),

            "recent_activity": Order.objects.select_related(
                "customer"
            ).order_by("-created_at")[:8],
        }
    )


# --------------------------------------------------
# PRODUCT MANAGEMENT
# --------------------------------------------------

@admin_required
def manage_products(request):

    products = Product.objects.select_related(
        "category"
    ).prefetch_related(
        "variants"
    ).order_by("-created_at")

    return render(
        request,
        "dashboard/manage_products.html",
        {"products": products}
    )


# --------------------------------------------------
# ADD PRODUCT WITH MULTIPLE PACK SIZES
# --------------------------------------------------

@admin_required
def admin_product_add(request):

    form = AdminProductForm(
        request.POST or None,
        request.FILES or None
    )

    formset = ProductVariantFormSet(
        request.POST or None,
        instance=form.instance,
        prefix="variants"
    )

    if request.method == "POST":

        if form.is_valid() and formset.is_valid():

            try:
                with transaction.atomic():

                    product = form.save()

                    formset.instance = product
                    formset.save()

                messages.success(
                    request,
                    f"{product.name} and its pack sizes added successfully."
                )

                return redirect("manage_products")

            except Exception:
                messages.error(
                    request,
                    "Unable to save product or pack sizes. "
                    "Please check SKU values and try again."
                )

    return render(
        request,
        "dashboard/product_form.html",
        {
            "form": form,
            "formset": formset,
            "page_title": "Add Product",
        }
    )


# --------------------------------------------------
# EDIT PRODUCT AND PACK SIZES
# --------------------------------------------------

@admin_required
def admin_product_edit(request, product_id):

    product = get_object_or_404(
        Product,
        pk=product_id
    )

    form = AdminProductForm(
        request.POST or None,
        request.FILES or None,
        instance=product
    )

    formset = ProductVariantFormSet(
        request.POST or None,
        instance=product,
        prefix="variants"
    )

    if request.method == "POST":

        if form.is_valid() and formset.is_valid():

            try:
                with transaction.atomic():

                    product = form.save()

                    formset.instance = product
                    formset.save()

                messages.success(
                    request,
                    f"{product.name} and its pack sizes updated successfully."
                )

                return redirect("manage_products")

            except Exception:
                messages.error(
                    request,
                    "Unable to update product or pack sizes. "
                    "Please check SKU values and try again."
                )

    return render(
        request,
        "dashboard/product_form.html",
        {
            "form": form,
            "formset": formset,
            "page_title": "Edit Product",
            "product": product,
        }
    )


# --------------------------------------------------
# DELETE PRODUCT
# --------------------------------------------------

@admin_required
@require_POST
def admin_product_delete(request, product_id):

    product = get_object_or_404(
        Product,
        pk=product_id
    )

    product_name = product.name

    product.delete()

    messages.success(
        request,
        f"{product_name} deleted successfully."
    )

    return redirect("manage_products")


# --------------------------------------------------
# ORDER MANAGEMENT
# --------------------------------------------------

@admin_required
def manage_orders(request):

    orders = Order.objects.select_related(
        "customer"
    ).order_by("-created_at")

    return render(
        request,
        "dashboard/manage_orders.html",
        {
            "orders": orders,
            "status_choices": Order.Status.choices,
            "payment_status_choices": [
                ("pending", "Pending"),
                ("cod_due", "COD due"),
                ("paid", "Paid"),
                ("failed", "Failed"),
                ("refunded", "Refunded"),
            ],
        }
    )


# --------------------------------------------------
# CUSTOMER MANAGEMENT
# --------------------------------------------------

@admin_required
def manage_customers(request):

    customers = User.objects.filter(
        role=User.Role.CUSTOMER
    ).order_by("-date_joined")

    return render(
        request,
        "dashboard/manage_customers.html",
        {"customers": customers}
    )


# --------------------------------------------------
# ADMIN REGISTRATION (INVITATION CODE PROTECTED)
# --------------------------------------------------

def admin_register(request):
    if request.user.is_authenticated:
        return redirect("admin_dashboard" if request.user.is_staff else "home")

    form = AdminRegistrationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, "Administrator account created successfully.")
        return redirect("admin_dashboard")

    return render(request, "dashboard/admin_register.html", {"form": form})


# --------------------------------------------------
# CATEGORY MANAGEMENT
# --------------------------------------------------

@admin_required
def manage_categories(request):
    categories = Category.objects.prefetch_related("products").order_by("name")
    return render(request, "dashboard/manage_categories.html", {"categories": categories})


@admin_required
def admin_category_add(request):
    form = CategoryForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Category added successfully.")
        return redirect("manage_categories")
    return render(request, "dashboard/category_form.html", {"form": form, "page_title": "Add Category"})


@admin_required
def admin_category_edit(request, category_id):
    category = get_object_or_404(Category, pk=category_id)
    form = CategoryForm(request.POST or None, request.FILES or None, instance=category)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Category updated successfully.")
        return redirect("manage_categories")
    return render(request, "dashboard/category_form.html", {"form": form, "category": category, "page_title": "Edit Category"})


@admin_required
@require_POST
def admin_category_delete(request, category_id):
    category = get_object_or_404(Category, pk=category_id)
    if category.products.exists():
        messages.error(request, "This category has products. Move or delete those products before deleting the category.")
    else:
        category.delete()
        messages.success(request, "Category deleted successfully.")
    return redirect("manage_categories")


# --------------------------------------------------
# ADMIN AND NOTIFICATION MANAGEMENT
# --------------------------------------------------

@admin_required
def manage_admins(request):
    admins = User.objects.filter(is_staff=True).order_by("-date_joined")
    return render(request, "dashboard/manage_admins.html", {"admins": admins})


@admin_required
def admin_notifications(request):
    notifications = Notification.objects.filter(recipient=request.user).order_by("-created_at")
    return render(request, "dashboard/notifications.html", {"notifications": notifications})


@admin_required
@require_POST
def update_order_status(request, order_id):
    order = get_object_or_404(Order, pk=order_id)
    status = request.POST.get("status", "")
    valid = dict(Order.Status.choices)
    if status not in valid:
        messages.error(request, "Invalid order status.")
        return redirect("manage_orders")
    order.status = status
    order.save(update_fields=["status", "updated_at"])
    Notification.objects.create(
        recipient=order.customer,
        title="Order status updated",
        message=f"Your Deshio Foods order #{order.pk} is now {valid[status]}.",
        target_url=f"/orders/{order.pk}/",
    )
    messages.success(request, f"Order #{order.pk} status updated.")
    return redirect("manage_orders")


@admin_required
@require_POST
def update_payment_status(request, order_id):
    order = get_object_or_404(Order, pk=order_id)
    allowed = {"pending", "cod_due", "paid", "failed", "refunded"}
    payment_status = request.POST.get("payment_status", "")
    if payment_status not in allowed:
        messages.error(request, "Invalid payment status.")
        return redirect("manage_orders")
    order.payment_status = payment_status
    order.save(update_fields=["payment_status", "updated_at"])
    try:
        payment = order.payment
        if payment_status == "paid":
            payment.status = Payment.Status.SUCCESS
        elif payment_status == "failed":
            payment.status = Payment.Status.FAILED
        elif payment_status == "refunded":
            payment.status = Payment.Status.REFUNDED
        else:
            payment.status = Payment.Status.PENDING
        payment.save(update_fields=["status", "updated_at"])
    except Payment.DoesNotExist:
        pass
    Notification.objects.create(
        recipient=order.customer,
        title="Payment status updated",
        message=f"Payment status for order #{order.pk} is now {payment_status.replace('_', ' ').title()}.",
        target_url=f"/orders/{order.pk}/",
    )
    messages.success(request, f"Payment status for order #{order.pk} updated.")
    return redirect("manage_orders")
