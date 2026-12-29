
from django.urls import path
from . import views

urlpatterns = [
    path("", views.cart_detail, name="cart_detail"),

    # Legacy product cart
    path("add/<int:product_id>/", views.add_to_cart, name="add_to_cart"),

    # New pack-size variant cart
    path(
        "add-variant/<int:variant_id>/",
        views.add_variant_to_cart,
        name="add_variant_to_cart"
    ),

    # Update and remove both product and variant cart items
    path("update/<str:item_key>/", views.update_cart, name="update_cart"),
    path("remove/<str:item_key>/", views.remove_from_cart, name="remove_from_cart"),
]
