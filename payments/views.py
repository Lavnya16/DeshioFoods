import os
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from orders.models import Order
from .models import Payment

@login_required
def payment_checkout(request, order_id):
    order = get_object_or_404(Order, pk=order_id, customer=request.user, payment_method=Order.PaymentMethod.ONLINE)
    payment = get_object_or_404(Payment, order=order, method=Payment.Method.ONLINE)
    if payment.status == Payment.Status.SUCCESS:
        return redirect("order_success", order_id=order.pk)
    return render(request, "payments/checkout.html", {"order": order, "payment": payment, "razorpay_key_id": os.environ.get("RAZORPAY_KEY_ID", "")})

@login_required
@require_POST
def payment_verify(request, order_id):
    order = get_object_or_404(Order, pk=order_id, customer=request.user, payment_method=Order.PaymentMethod.ONLINE)
    payment = get_object_or_404(Payment, order=order, method=Payment.Method.ONLINE)
    payment_id = request.POST.get("razorpay_payment_id", "")
    gateway_order_id = request.POST.get("razorpay_order_id", "")
    signature = request.POST.get("razorpay_signature", "")
    if not all([payment_id, gateway_order_id, signature]) or gateway_order_id != payment.gateway_order_id:
        messages.error(request, "Payment verification details are invalid.")
        return redirect("payment_checkout", order_id=order.pk)
    try:
        import razorpay
        client = razorpay.Client(auth=(os.environ["RAZORPAY_KEY_ID"], os.environ["RAZORPAY_KEY_SECRET"]))
        client.utility.verify_payment_signature({"razorpay_order_id": gateway_order_id, "razorpay_payment_id": payment_id, "razorpay_signature": signature})
        with transaction.atomic():
            payment.status = Payment.Status.SUCCESS
            payment.gateway_payment_id = payment_id
            payment.save(update_fields=["status", "gateway_payment_id", "updated_at"])
            order.payment_status = "paid"
            order.save(update_fields=["payment_status", "updated_at"])
        messages.success(request, "Online payment verified successfully.")
        return redirect("order_success", order_id=order.pk)
    except Exception:
        payment.status = Payment.Status.FAILED
        payment.save(update_fields=["status", "updated_at"])
        messages.error(request, "Payment could not be verified. Please contact support before retrying.")
        return redirect("payment_checkout", order_id=order.pk)
