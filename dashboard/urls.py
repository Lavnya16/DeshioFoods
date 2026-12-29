from django.urls import path
from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("admin-login/", views.admin_login, name="admin_login"),
    path("admin-register/", views.admin_register, name="admin_register"),

    path("platform-admin/", views.admin_dashboard, name="admin_dashboard"),
    path("platform-admin/products/", views.manage_products, name="manage_products"),
    path("platform-admin/products/add/", views.admin_product_add, name="admin_product_add"),
    path("platform-admin/products/<int:product_id>/edit/", views.admin_product_edit, name="admin_product_edit"),
    path("platform-admin/products/<int:product_id>/delete/", views.admin_product_delete, name="admin_product_delete"),

    path("platform-admin/categories/", views.manage_categories, name="manage_categories"),
    path("platform-admin/categories/add/", views.admin_category_add, name="admin_category_add"),
    path("platform-admin/categories/<int:category_id>/edit/", views.admin_category_edit, name="admin_category_edit"),
    path("platform-admin/categories/<int:category_id>/delete/", views.admin_category_delete, name="admin_category_delete"),

    path("platform-admin/orders/", views.manage_orders, name="manage_orders"),
    path("platform-admin/orders/<int:order_id>/status/", views.update_order_status, name="update_order_status"),
    path("platform-admin/orders/<int:order_id>/payment-status/", views.update_payment_status, name="update_payment_status"),
    path("platform-admin/customers/", views.manage_customers, name="manage_customers"),
    path("platform-admin/admins/", views.manage_admins, name="manage_admins"),
    path("platform-admin/notifications/", views.admin_notifications, name="admin_notifications"),
]
