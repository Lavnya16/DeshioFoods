from django.db import migrations

def seed_categories(apps, schema_editor):
    Category = apps.get_model("catalog", "Category")
    items = [
        ("Classic Salted Banana Chips", "classic-salted-banana-chips", "Crispy banana chips with a classic salted finish."),
        ("Masala Banana Chips", "masala-banana-chips", "Banana chips with a bold Indian masala flavour."),
        ("Spicy Banana Chips", "spicy-banana-chips", "A spicy, crunchy banana chips favourite."),
        ("Peri Peri Banana Chips", "peri-peri-banana-chips", "Tangy peri peri seasoned banana chips."),
        ("Sweet Banana Chips", "sweet-banana-chips", "Lightly sweet, crisp banana chips."),
    ]
    for name, slug, description in items:
        if not Category.objects.filter(name=name).exists():
            candidate = slug
            suffix = 2
            while Category.objects.filter(slug=candidate).exists():
                candidate = f"{slug}-{suffix}"
                suffix += 1
            Category.objects.create(slug=candidate, name=name, description=description, is_active=True)

def unseed_categories(apps, schema_editor):
    # Keep seeded categories on reverse migration; products may already reference them.
    pass

class Migration(migrations.Migration):
    dependencies = [("catalog", "0001_initial")]
    operations = [migrations.RunPython(seed_categories, unseed_categories)]
