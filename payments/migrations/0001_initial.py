import django.db.models.deletion
from django.db import migrations, models

class Migration(migrations.Migration):
    initial = True
    dependencies = [('orders','0001_initial')]
    operations = [migrations.CreateModel(name='Payment', fields=[
        ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
        ('method', models.CharField(choices=[('cod','Cash on Delivery'),('online','Online')], max_length=10)),
        ('status', models.CharField(choices=[('pending','Pending'),('success','Success'),('failed','Failed'),('refunded','Refunded')], default='pending', max_length=10)),
        ('gateway', models.CharField(blank=True, max_length=40)), ('gateway_order_id', models.CharField(blank=True, max_length=120)),
        ('gateway_payment_id', models.CharField(blank=True, max_length=120)), ('amount', models.DecimalField(decimal_places=2, max_digits=12)),
        ('created_at', models.DateTimeField(auto_now_add=True)), ('updated_at', models.DateTimeField(auto_now=True)),
        ('order', models.OneToOneField(on_delete=django.db.models.deletion.PROTECT, related_name='payment', to='orders.order')),
    ])]
