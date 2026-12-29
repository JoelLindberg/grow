from django.db import migrations

from workouts.services import sync_core_exercises


def sync_exercises_forward(apps, schema_editor):
    Exercise = apps.get_model("workouts", "Exercise")
    sync_core_exercises(exercise_model=Exercise)


def noop(apps, schema_editor):
    pass


class Migration(migrations.Migration):

    dependencies = [
        ("workouts", "0007_exercise_is_core_exercise_secondary_muscle_groups_and_more"),
    ]

    operations = [
        migrations.RunPython(sync_exercises_forward, noop),
    ]
