
from decimal import Decimal

from django.contrib import messages
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST

from catalog.models import Product, ProductVariant


def get_cart(request):
    cart = request.session.get("shopping_cart")
    if not isinstance(cart, dict):
        cart = {}

    request.session["shopping_cart"] = cart
    return cart


def cart_detail(request):
    cart = get_cart(request)
    items = []
    total = Decimal("0.00")
    cleaned = {}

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
                    "product", "product__category"
                ).get(
                    pk=variant_id,
                    is_active=True,
                    product__is_active=True,
                    product__category__is_active=True
                )
            except (ValueError, ProductVariant.DoesNotExist):
                continue

            if variant.stock < 1:
                continue

            quantity = min(quantity, variant.stock)
            cleaned[key] = quantity
            subtotal = variant.price * quantity
            total += subtotal

            items.append({
                "key": key,
                "product": variant.product,
                "variant": variant,
                "pack_size": variant.pack_size,
                "price": variant.price,
                "stock": variant.stock,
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
                    category__is_active=True
                )
            except (ValueError, Product.DoesNotExist):
                continue

            if product.stock < 1:
                continue

            quantity = min(quantity, product.stock)
            cleaned[str(product.id)] = quantity
            subtotal = product.price * quantity
            total += subtotal

            items.append({
                "key": str(product.id),
                "product": product,
                "variant": None,
                "pack_size": "",
                "price": product.price,
                "stock": product.stock,
                "quantity": quantity,
                "subtotal": subtotal,
            })

    request.session["shopping_cart"] = cleaned
    request.session.modified = True

    return render(request, "cart/cart.html", {
        "items": items,
        "total": total,
    })


@require_POST
def add_to_cart(request, product_id):
    product = get_object_or_404(
        Product,
        pk=product_id,
        is_active=True,
        category__is_active=True
    )

    cart = get_cart(request)
    key = str(product.id)

    try:
        requested = max(1, int(request.POST.get("quantity", 1)))
    except (ValueError, TypeError):
        requested = 1

    current = int(cart.get(key, 0))

    if product.stock <= 0:
        messages.error(request, "This product is out of stock.")
    elif current + requested > product.stock:
        messages.warning(request, f"Only {product.stock} unit(s) are available.")
    else:
        cart[key] = current + requested
        messages.success(request, f"{product.name} added to cart.")

    request.session.modified = True
    return redirect("cart_detail")


@require_POST
def add_variant_to_cart(request, variant_id):
    variant = get_object_or_404(
        ProductVariant.objects.select_related("product"),
        pk=variant_id,
        is_active=True,
        product__is_active=True,
        product__category__is_active=True
    )

    cart = get_cart(request)
    key = f"v_{variant.id}"

    try:
        requested = max(1, int(request.POST.get("quantity", 1)))
    except (ValueError, TypeError):
        requested = 1

    current = int(cart.get(key, 0))

    if variant.stock <= 0:
        messages.error(request, "This pack size is out of stock.")
    elif current + requested > variant.stock:
        messages.warning(request, f"Only {variant.stock} pack(s) are available.")
    else:
        cart[key] = current + requested
        messages.success(
            request,
            f"{variant.product.name} ({variant.pack_size}) added to cart."
        )

    request.session.modified = True
    return redirect("cart_detail")


@require_POST
def update_cart(request, item_key):
    cart = get_cart(request)

    if item_key not in cart:
        return redirect("cart_detail")

    try:
        quantity = int(request.POST.get("quantity", 1))
    except (ValueError, TypeError):
        quantity = 1

    if item_key.startswith("v_"):
        try:
            variant_id = int(item_key[2:])
            variant = get_object_or_404(ProductVariant, pk=variant_id)
        except ValueError:
            cart.pop(item_key, None)
            request.session.modified = True
            return redirect("cart_detail")

        if quantity <= 0 or not variant.is_active or variant.stock <= 0:
            cart.pop(item_key, None)
        else:
            cart[item_key] = min(quantity, variant.stock)

    else:
        try:
            product_id = int(item_key)
            product = get_object_or_404(Product, pk=product_id)
        except ValueError:
            cart.pop(item_key, None)
            request.session.modified = True
            return redirect("cart_detail")

        if quantity <= 0 or not product.is_active or product.stock <= 0:
            cart.pop(item_key, None)
        else:
            cart[item_key] = min(quantity, product.stock)

    request.session.modified = True
    return redirect("cart_detail")


@require_POST
def remove_from_cart(request, item_key):
    cart = get_cart(request)
    cart.pop(item_key, None)
    request.session.modified = True
    return redirect("cart_detail")
