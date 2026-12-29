from django.urls import path
from . import views
urlpatterns = [
    path("checkout/<int:order_id>/", views.payment_checkout, name="payment_checkout"),
    path("verify/<int:order_id>/", views.payment_verify, name="payment_verify"),
]
