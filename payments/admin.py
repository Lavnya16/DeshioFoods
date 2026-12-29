from django.contrib import admin
from .models import Payment

@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ("order", "method", "amount", "status", "gateway", "created_at")
    list_filter = ("method", "status", "gateway")
    search_fields = ("order__id", "gateway_order_id", "gateway_payment_id")
    list_editable = ("status",)
    readonly_fields = ("order", "method", "amount", "gateway_order_id", "gateway_payment_id", "created_at", "updated_at")

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        obj.order.payment_status = "paid" if obj.status == Payment.Status.SUCCESS else ("cod_due" if obj.method == Payment.Method.COD else obj.status)
        obj.order.save(update_fields=["payment_status", "updated_at"])
