import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models

class Migration(migrations.Migration):
    initial = True
    dependencies = [migrations.swappable_dependency(settings.AUTH_USER_MODEL), ('catalog','0001_initial')]
    operations = [
        migrations.CreateModel(name='Order', fields=[
            ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
            ('full_name', models.CharField(max_length=150)), ('phone', models.CharField(max_length=20)),
            ('email', models.EmailField(blank=True, max_length=254)), ('address', models.TextField()),
            ('city', models.CharField(max_length=80)), ('state', models.CharField(max_length=80)), ('pincode', models.CharField(max_length=10)),
            ('subtotal', models.DecimalField(decimal_places=2, max_digits=12)), ('shipping_charge', models.DecimalField(decimal_places=2, default=0, max_digits=8)),
            ('total_amount', models.DecimalField(decimal_places=2, max_digits=12)),
            ('payment_method', models.CharField(choices=[('cod','Cash on Delivery'),('online','Online Payment')], max_length=10)),
            ('payment_status', models.CharField(default='pending', max_length=20)),
            ('status', models.CharField(choices=[('placed','Placed'),('confirmed','Confirmed'),('processing','Processing'),('shipped','Shipped'),('delivered','Delivered'),('cancelled','Cancelled')], default='placed', max_length=15)),
            ('created_at', models.DateTimeField(auto_now_add=True)), ('updated_at', models.DateTimeField(auto_now=True)),
            ('customer', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='customer_orders', to=settings.AUTH_USER_MODEL)),
        ]),
        migrations.CreateModel(name='OrderItem', fields=[
            ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
            ('product_name', models.CharField(max_length=200)), ('unit_price', models.DecimalField(decimal_places=2, max_digits=10)),
            ('quantity', models.PositiveIntegerField()), ('line_total', models.DecimalField(decimal_places=2, max_digits=12)),
            ('order', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='items', to='orders.order')),
            ('product', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='order_items', to='catalog.product')),
            ('seller', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='seller_order_items', to=settings.AUTH_USER_MODEL)),
        ]),
    ]
