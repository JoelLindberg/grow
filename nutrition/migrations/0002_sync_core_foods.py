from django.db import migrations

from nutrition.services import sync_core_foods


def sync_foods_forward(apps, schema_editor):
    FoodItem = apps.get_model("nutrition", "FoodItem")
    sync_core_foods(food_model=FoodItem)


def noop(apps, schema_editor):
    pass


class Migration(migrations.Migration):

    dependencies = [
        ("nutrition", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(sync_foods_forward, noop),
    ]
