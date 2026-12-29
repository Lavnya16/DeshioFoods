from django.contrib import admin
from .models import Order, OrderItem

class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ("product_name", "unit_price", "quantity", "line_total", "seller")

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("id", "customer", "total_amount", "payment_method", "payment_status", "status", "created_at")
    list_filter = ("status", "payment_method", "payment_status", "created_at")
    search_fields = ("id", "customer__username", "phone", "full_name")
    list_editable = ("status",)
    inlines = [OrderItemInline]
