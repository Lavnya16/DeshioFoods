
from decimal import Decimal
import os

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import render, redirect, get_object_or_404

from catalog.models import Product, ProductVariant
from cart.views import get_cart
from payments.models import Payment
from notifications.models import Notification
from accounts.models import User
from .forms import CheckoutForm
from .models import Order, OrderItem


LOW_STOCK_LIMIT = 5


def notify_admins(title, message, target_url):
    admin_users = User.objects.filter(
        is_staff=True,
        is_active=True
    )

    Notification.objects.bulk_create([
        Notification(
            recipient=admin,
            title=title,
            message=message,
            target_url=target_url,
        )
        for admin in admin_users
    ])


def notify_stock_status(product, stock, pack_size="", previous_stock=None):
    if stock == 0:
        title = "Out of Stock Alert"
        message = (
            f"{product.name} {pack_size} is now out of stock."
        )

    elif stock <= LOW_STOCK_LIMIT and (
        previous_stock is None or previous_stock > LOW_STOCK_LIMIT
    ):
        title = "Low Stock Alert"
        message = (
            f"Only {stock} units of {product.name} "
            f"{pack_size} are remaining."
        )

    else:
        return

    notify_admins(
        title=title,
        message=message,
        target_url="/platform-admin/products/",
    )


def get_checkout_items(cart):
    items = []
    total = Decimal("0.00")

    for key, raw_quantity in cart.items():

        try:
            quantity = int(raw_quantity)
        except (ValueError, TypeError):
            continue

        if quantity < 1:
            continue

        if str(key).startswith("v_"):

            try:
                variant_id = int(str(key)[2:])

                variant = ProductVariant.objects.select_related(
                    "product",
                    "product__category"
                ).get(
                    pk=variant_id,
                    is_active=True,
                    product__is_active=True,
                    product__category__is_active=True,
                )

            except (ValueError, ProductVariant.DoesNotExist):
                continue

            if variant.stock < quantity:
                continue

            subtotal = variant.price * quantity
            total += subtotal

            items.append({
                "product": variant.product,
                "variant": variant,
                "pack_size": variant.pack_size,
                "price": variant.price,
                "quantity": quantity,
                "subtotal": subtotal,
            })

        else:

            try:
                product = Product.objects.select_related(
                    "category"
                ).get(
                    pk=int(key),
                    is_active=True,
                    category__is_active=True,
                )

            except (ValueError, Product.DoesNotExist):
                continue

            if product.stock < quantity:
                continue

            subtotal = product.price * quantity
            total += subtotal

            items.append({
                "product": product,
                "variant": None,
                "pack_size": "",
                "price": product.price,
                "quantity": quantity,
                "subtotal": subtotal,
            })

    return items, total


@login_required
def checkout(request):

    if request.user.is_staff or request.user.role != User.Role.CUSTOMER:
        messages.error(
            request,
            "Please use a customer account to place an order."
        )
        return redirect("home")

    cart = get_cart(request)

    items, total = get_checkout_items(cart)

    if not items:
        messages.warning(
            request,
            "Your cart is empty or products are no longer available."
        )
        return redirect("cart_detail")

    initial = {
        "full_name": (
            request.user.get_full_name()
            or request.user.username
        ),
        "email": request.user.email,
        "phone": request.user.phone,
    }

    form = CheckoutForm(
        request.POST or None,
        initial=initial
    )

    if request.method == "POST" and form.is_valid():

        method = form.cleaned_data["payment_method"]

        if method == Order.PaymentMethod.ONLINE and not (
            os.getenv("RAZORPAY_KEY_ID")
            and os.getenv("RAZORPAY_KEY_SECRET")
        ):
            form.add_error(
                "payment_method",
                "Online payment is not configured. "
                "Please configure Razorpay keys or choose COD."
            )

            return render(
                request,
                "orders/checkout.html",
                {
                    "form": form,
                    "items": items,
                    "total": total,
                },
            )

        try:

            with transaction.atomic():

                variant_ids = [
                    item["variant"].pk
                    for item in items
                    if item["variant"] is not None
                ]

                product_ids = [
                    item["product"].pk
                    for item in items
                    if item["variant"] is None
                ]

                locked_variants = {
                    variant.pk: variant
                    for variant in ProductVariant.objects.select_for_update().filter(
                        pk__in=variant_ids,
                        is_active=True,
                        product__is_active=True,
                        product__category__is_active=True,
                    )
                }

                locked_products = {
                    product.pk: product
                    for product in Product.objects.select_for_update().filter(
                        pk__in=product_ids,
                        is_active=True,
                        category__is_active=True,
                    )
                }

                # Recheck stock before order creation.

                for item in items:

                    if item["variant"] is not None:

                        current = locked_variants.get(
                            item["variant"].pk
                        )

                    else:

                        current = locked_products.get(
                            item["product"].pk
                        )

                    if not current or current.stock < item["quantity"]:

                        raise ValueError(
                            f"Stock changed for {item['product'].name}. "
                            "Please update your cart."
                        )

                data = form.cleaned_data

                payment_status = (
                    "cod_due"
                    if method == Order.PaymentMethod.COD
                    else "pending"
                )

                order = Order.objects.create(
                    customer=request.user,
                    full_name=data["full_name"],
                    phone=data["phone"],
                    email=data.get("email", ""),
                    address=data["address"],
                    city=data["city"],
                    state=data["state"],
                    pincode=data["pincode"],
                    subtotal=total,
                    shipping_charge=Decimal("0.00"),
                    total_amount=total,
                    payment_method=method,
                    payment_status=payment_status,
                )

                # Create order items and deduct inventory.

                for item in items:

                    product = item["product"]
                    variant = item["variant"]
                    quantity = item["quantity"]

                    if variant is not None:

                        current_variant = locked_variants[variant.pk]

                        OrderItem.objects.create(
                            order=order,
                            product=product,
                            variant=current_variant,
                            pack_size=current_variant.pack_size,
                            seller=None,
                            product_name=product.name,
                            unit_price=current_variant.price,
                            quantity=quantity,
                            line_total=item["subtotal"],
                        )

                        previous_stock = current_variant.stock
                        current_variant.stock -= quantity

                        current_variant.save(
                            update_fields=[
                                "stock",
                                "updated_at"
                            ]
                        )

                        # Variant stock notification.

                        notify_stock_status(
                            product=product,
                            stock=current_variant.stock,
                            pack_size=f"({current_variant.pack_size})",
                            previous_stock=previous_stock,
                        )

                    else:

                        current_product = locked_products[product.pk]

                        OrderItem.objects.create(
                            order=order,
                            product=current_product,
                            variant=None,
                            pack_size="",
                            seller=None,
                            product_name=product.name,
                            unit_price=current_product.price,
                            quantity=quantity,
                            line_total=item["subtotal"],
                        )

                        previous_stock = current_product.stock
                        current_product.stock -= quantity

                        current_product.save(
                            update_fields=[
                                "stock",
                                "updated_at"
                            ]
                        )

                        # Legacy product stock notification.

                        notify_stock_status(
                            product=product,
                            stock=current_product.stock,
                            previous_stock=previous_stock,
                        )

                # New order notification for administrators.

                notify_admins(
                    title=f"New Order #{order.pk}",
                    message=(
                        f"{order.full_name} placed a new order "
                        f"worth ₹{order.total_amount}."
                    ),
                    target_url="/platform-admin/orders/",
                )

                # Create payment record.

                payment = Payment.objects.create(
                    order=order,
                    method=method,
                    amount=total,
                    status=Payment.Status.PENDING,
                    gateway=(
                        ""
                        if method == Order.PaymentMethod.COD
                        else "razorpay"
                    ),
                )

                # Razorpay online payment.

                if method == Order.PaymentMethod.ONLINE:

                    import razorpay

                    client = razorpay.Client(
                        auth=(
                            os.environ["RAZORPAY_KEY_ID"],
                            os.environ["RAZORPAY_KEY_SECRET"],
                        )
                    )

                    gateway_order = client.order.create({
                        "amount": int(total * 100),
                        "currency": "INR",
                        "receipt": f"deshio_{order.pk}",
                    })

                    payment.gateway_order_id = gateway_order["id"]

                    payment.save(
                        update_fields=[
                            "gateway_order_id",
                            "updated_at"
                        ]
                    )

        except ValueError as error:

            messages.error(request, str(error))
            return redirect("cart_detail")

        except Exception:

            messages.error(
                request,
                "We could not create your order or start "
                "the online payment. Please try again. "
                "Your cart has been kept."
            )

            return redirect("cart_detail")

        # Clear cart after successful order creation.

        request.session["shopping_cart"] = {}
        request.session.modified = True

        if method == Order.PaymentMethod.ONLINE:

            return redirect(
                "payment_checkout",
                order_id=order.pk
            )

        messages.success(
            request,
            "Order placed successfully. "
            "Pay cash when your order is delivered."
        )

        return redirect(
            "order_success",
            order_id=order.pk
        )

    return render(
        request,
        "orders/checkout.html",
        {
            "form": form,
            "items": items,
            "total": total,
        },
    )


@login_required
def order_success(request, order_id):

    order = get_object_or_404(
        Order,
        pk=order_id,
        customer=request.user
    )

    return render(
        request,
        "orders/order_success.html",
        {"order": order}
    )


@login_required
def order_history(request):

    if request.user.is_staff or request.user.role != User.Role.CUSTOMER:
        return redirect("home")

    orders = Order.objects.filter(
        customer=request.user
    ).order_by("-created_at")

    return render(
        request,
        "orders/order_history.html",
        {"orders": orders}
    )


@login_required
def order_detail(request, order_id):

    if request.user.is_staff or request.user.role != User.Role.CUSTOMER:
        return redirect("home")

    order = get_object_or_404(
        Order,
        pk=order_id,
        customer=request.user
    )

    return render(
        request,
        "orders/order_detail.html",
        {
            "order": order,
            "order_status_steps": [
                (Order.Status.PLACED, "Placed"),
                (Order.Status.CONFIRMED, "Confirmed"),
                (Order.Status.PROCESSING, "Processing"),
                (Order.Status.SHIPPED, "Shipped"),
                (Order.Status.DELIVERED, "Delivered"),
            ],
        }
    )
