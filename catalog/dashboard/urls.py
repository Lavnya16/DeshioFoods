from django.urls import path
from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("control-room/", views.admin_login, name="admin_login"),
    path("control-room/register/", views.admin_register, name="admin_register"),
    path("control-room/logout/", views.admin_logout, name="admin_logout"),
    path("control-room/overview/", views.admin_dashboard, name="admin_dashboard"),
    path("control-room/admins/", views.manage_admins, name="manage_admins"),
    path("control-room/notifications/", views.admin_notifications, name="admin_notifications"),
    path("control-room/notifications/<int:notification_id>/read/", views.mark_notification_read, name="mark_notification_read"),
    path("control-room/categories/", views.manage_categories, name="manage_categories"),
    path("control-room/categories/add/", views.admin_category_add, name="admin_category_add"),
    path("control-room/categories/<int:category_id>/edit/", views.admin_category_edit, name="admin_category_edit"),
    path("control-room/categories/<int:category_id>/delete/", views.admin_category_delete, name="admin_category_delete"),
    path("control-room/products/", views.manage_products, name="manage_products"),
    path("control-room/products/add/", views.admin_product_add, name="admin_product_add"),
    path("control-room/products/<int:product_id>/edit/", views.admin_product_edit, name="admin_product_edit"),
    path("control-room/products/<int:product_id>/delete/", views.admin_product_delete, name="admin_product_delete"),
    path("control-room/orders/", views.manage_orders, name="manage_orders"),
    path("control-room/orders/<int:order_id>/status/", views.update_order_status, name="update_order_status"),
    path("control-room/orders/<int:order_id>/payment/", views.update_payment_status, name="update_payment_status"),
    path("control-room/customers/", views.manage_customers, name="manage_customers"),
]
