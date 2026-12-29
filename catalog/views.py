
from django.shortcuts import render, get_object_or_404
from django.db.models import Q

from .models import Product, Category


# --------------------------------------------------
# PRODUCT LIST
# --------------------------------------------------

def product_list(request):

    products = Product.objects.filter(
        is_active=True,
        category__is_active=True
    ).select_related(
        "category"
    ).prefetch_related(
        "variants"
    ).order_by("-created_at")

    categories = Category.objects.filter(
        is_active=True
    ).order_by("name")

    search_query = request.GET.get("q", "").strip()
    category_slug = request.GET.get("category", "").strip()

    if search_query:
        products = products.filter(
            Q(name__icontains=search_query) |
            Q(description__icontains=search_query) |
            Q(category__name__icontains=search_query)
        )

    if category_slug:
        products = products.filter(
            category__slug=category_slug
        )

    return render(
        request,
        "catalog/product_list.html",
        {
            "products": products,
            "categories": categories,
        }
    )


# --------------------------------------------------
# PRODUCT DETAIL WITH PACK SIZES
# --------------------------------------------------

def product_detail(request, slug):

    product = get_object_or_404(
        Product.objects.select_related(
            "category"
        ).prefetch_related(
            "variants",
            "gallery"
        ),
        slug=slug,
        is_active=True,
        category__is_active=True
    )

    variants = product.variants.filter(
        is_active=True
    ).order_by("weight_in_grams")

    return render(
        request,
        "catalog/product_detail.html",
        {
            "product": product,
            "variants": variants,
        }
    )
