import json
from pathlib import Path

from workouts.models import Exercise

CORE_EXERCISES_PATH = Path(__file__).resolve().parent / "data" / "core_exercises.json"


def load_core_exercises_data(json_path=None):
    """Load the core exercise definitions from JSON."""
    path = Path(json_path) if json_path else CORE_EXERCISES_PATH
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def sync_core_exercises(exercise_model=None, json_path=None):
    """
    Idempotently sync repo-managed core exercises from JSON into the database.

    Matching order:
    1. Exact `slug` match (allows safely renaming exercises without creating duplicates).
    2. Case-insensitive `name` match (migrates pre-slug rows cleanly).
    3. Create new Exercise row if neither exists.

    Custom user exercises (with different names and `is_core=False`) are left untouched.
    """
    model = exercise_model or Exercise
    entries = load_core_exercises_data(json_path=json_path)

    created_count = 0
    updated_count = 0

    for item in entries:
        slug = item["slug"]
        name = item["name"]
        muscle_group = item["muscle_group"]
        secondary = item.get("secondary_muscle_groups", [])
        description = item.get("description", "")

        existing = model.objects.filter(slug=slug).first()
        if existing is None:
            existing = model.objects.filter(name__iexact=name).first()

        if existing is not None:
            existing.slug = slug
            existing.name = name
            existing.muscle_group = muscle_group
            existing.secondary_muscle_groups = secondary
            existing.description = description
            existing.is_core = True
            existing.save()
            updated_count += 1
        else:
            model.objects.create(
                slug=slug,
                name=name,
                muscle_group=muscle_group,
                secondary_muscle_groups=secondary,
                description=description,
                is_core=True,
            )
            created_count += 1

    return {
        "created": created_count,
        "updated": updated_count,
        "total": len(entries),
    }
