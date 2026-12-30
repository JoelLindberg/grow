from decimal import Decimal
import json
from pathlib import Path

from nutrition.models import FoodItem

CORE_FOODS_PATH = Path(__file__).resolve().parent / "data" / "core_foods.json"

# Essential amino acid reference requirements (WHO/FAO/UNU adult mg per kg body weight per day).
# Methionine and Phenylalanine use standalone conservative targets when cysteine/tyrosine are not tracked separately.
ESSENTIAL_AMINO_ACIDS = [
    ("histidine", "Histidine", 10.0),
    ("isoleucine", "Isoleucine", 20.0),
    ("leucine", "Leucine", 39.0),
    ("lysine", "Lysine", 30.0),
    ("methionine", "Methionine", 10.4),
    ("phenylalanine", "Phenylalanine", 15.0),
    ("threonine", "Threonine", 15.0),
    ("tryptophan", "Tryptophan", 4.0),
    ("valine", "Valine", 26.0),
]

# Key vitamins and minerals relevant to plant-based weekly nutrition checks.
# Format: (json_key, display_label, unit, daily_reference_target, group)
MICRONUTRIENT_TARGETS = [
    ("vitamin_b12_mcg", "Vitamin B12", "µg", 2.4, "Vitamins"),
    ("vitamin_d_mcg", "Vitamin D", "µg", 15.0, "Vitamins"),
    ("folate_mcg", "Folate (B9)", "µg", 400.0, "Vitamins"),
    ("vitamin_c_mg", "Vitamin C", "mg", 90.0, "Vitamins"),
    ("vitamin_a_mcg", "Vitamin A", "µg", 900.0, "Vitamins"),
    ("vitamin_e_mg", "Vitamin E", "mg", 15.0, "Vitamins"),
    ("vitamin_k_mcg", "Vitamin K", "µg", 120.0, "Vitamins"),
    ("calcium_mg", "Calcium", "mg", 1000.0, "Minerals"),
    ("iron_mg", "Iron", "mg", 12.0, "Minerals"),
    ("zinc_mg", "Zinc", "mg", 11.0, "Minerals"),
    ("magnesium_mg", "Magnesium", "mg", 400.0, "Minerals"),
    ("potassium_mg", "Potassium", "mg", 3400.0, "Minerals"),
    ("selenium_mcg", "Selenium", "µg", 55.0, "Minerals"),
    ("iodine_mcg", "Iodine", "µg", 150.0, "Minerals"),
]


def load_core_foods_data(json_path=None):
    """Load the core plant-based food definitions from JSON."""
    path = Path(json_path) if json_path else CORE_FOODS_PATH
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def sync_core_foods(food_model=None, json_path=None):
    """
    Idempotently sync repo-managed core foods from JSON into the database.

    Matching order:
    1. Exact `slug` match (allows safely renaming foods without creating duplicates).
    2. Case-insensitive `name` match.
    3. Create new FoodItem row if neither exists.

    Custom user foods (with different names and `is_core=False`) are left untouched.
    """
    model = food_model or FoodItem
    model_field_names = {f.name for f in model._meta.get_fields()}
    entries = load_core_foods_data(json_path=json_path)

    created_count = 0
    updated_count = 0

    for item in entries:
        slug = item["slug"]
        name = item["name"]

        existing = model.objects.filter(slug=slug).first()
        if existing is None:
            existing = model.objects.filter(name__iexact=name).first()

        fields = {
            "slug": slug,
            "name": name,
            "category": item.get("category", "Other"),
            "is_core": True,
            "default_serving_g": int(item.get("default_serving_g", 100)),
            "default_serving_label": item.get("default_serving_label", "1 serving (~100g)"),
            "calories_kcal": Decimal(str(item.get("calories_kcal", 0))),
            "protein_g": Decimal(str(item.get("protein_g", 0))),
            "carbs_g": Decimal(str(item.get("carbs_g", 0))),
            "fat_g": Decimal(str(item.get("fat_g", 0))),
            "saturated_fat_g": Decimal(str(item.get("saturated_fat_g", 0))),
            "fiber_g": Decimal(str(item.get("fiber_g", 0))),
            "omega3_g": Decimal(str(item.get("omega3_g", 0))),
            "omega6_g": Decimal(str(item.get("omega6_g", 0))),
            "amino_acids_mg": item.get("amino_acids_mg", {}),
            "micronutrients": item.get("micronutrients", {}),
            "source_notes": item.get("source_notes", ""),
        }
        if "values_per_serving" in model_field_names:
            fields["values_per_serving"] = bool(item.get("values_per_serving", False))

        if existing is not None:
            for key, value in fields.items():
                setattr(existing, key, value)
            existing.save()
            updated_count += 1
        else:
            model.objects.create(**fields)
            created_count += 1

    return {
        "created": created_count,
        "updated": updated_count,
        "total": len(entries),
    }


def _empty_nutrient_totals():
    amino_totals = {}
    for key, _, _ in ESSENTIAL_AMINO_ACIDS:
        amino_totals[key] = 0.0

    micro_totals = {}
    for key, _, _, _, _ in MICRONUTRIENT_TARGETS:
        micro_totals[key] = 0.0

    return {
        "calories_kcal": 0.0,
        "protein_g": 0.0,
        "carbs_g": 0.0,
        "fat_g": 0.0,
        "saturated_fat_g": 0.0,
        "fiber_g": 0.0,
        "omega3_g": 0.0,
        "omega6_g": 0.0,
        "amino_acids_mg": amino_totals,
        "micronutrients": micro_totals,
    }


def calculate_meal_nutrients(meal):
    """
    Calculate the approximate nutritional totals for a single serving of one Meal.
    """
    totals = _empty_nutrient_totals()

    for ingredient in meal.ingredients.all():
        food = ingredient.food_item
        factor = ingredient.factor_per_100g

        totals["calories_kcal"] += float(food.calories_kcal) * factor
        totals["protein_g"] += float(food.protein_g) * factor
        totals["carbs_g"] += float(food.carbs_g) * factor
        totals["fat_g"] += float(food.fat_g) * factor
        totals["saturated_fat_g"] += float(food.saturated_fat_g) * factor
        totals["fiber_g"] += float(food.fiber_g) * factor
        totals["omega3_g"] += float(food.omega3_g) * factor
        totals["omega6_g"] += float(food.omega6_g) * factor

        food_aminos = food.amino_acids_mg or {}
        for key, _, _ in ESSENTIAL_AMINO_ACIDS:
            totals["amino_acids_mg"][key] += float(food_aminos.get(key, 0.0)) * factor

        food_micros = food.micronutrients or {}
        for key, _, _, _, _ in MICRONUTRIENT_TARGETS:
            totals["micronutrients"][key] += float(food_micros.get(key, 0.0)) * factor

    return totals


def _coverage_status(pct):
    if pct >= 100:
        return "covered"
    if pct >= 75:
        return "close"
    return "low"


def _determine_reference_weight_kg(latest_weight_kg, profile):
    """
    Choose a rough reference body weight (kg) for daily protein & amino acid targets:
    1. User's latest logged weight
    2. User's target weight from profile
    3. Default 75 kg fallback
    """
    if latest_weight_kg is not None and float(latest_weight_kg) > 0:
        return float(latest_weight_kg), "latest logged weight"
    if profile is not None and profile.target_weight_kg is not None and float(profile.target_weight_kg) > 0:
        return float(profile.target_weight_kg), "goal weight"
    return 75.0, "default 75 kg estimate"


def _determine_protein_target_g(reference_weight_kg, profile):
    """
    Estimate a rough daily protein target (g/day) based on body weight and long-term goals.
    """
    goals = []
    if profile is not None and profile.long_term_goals:
        goals = list(profile.long_term_goals)

    if "muscle_gain" in goals:
        per_kg = 1.6
        reason = "Muscle Gain (~1.6 g/kg)"
    elif "weight_loss" in goals:
        per_kg = 1.4
        reason = "Weight Loss (~1.4 g/kg)"
    elif "cardio" in goals:
        per_kg = 1.2
        reason = "Cardio (~1.2 g/kg)"
    else:
        per_kg = 1.0
        reason = "General baseline (~1.0 g/kg)"

    return round(reference_weight_kg * per_kg), reason


def build_weekly_nutrition_summary(meals, profile=None, latest_weight_kg=None):
    """
    Aggregate all active weekly meals into:
    - Weekly totals and estimated daily averages (weekly / 7)
    - Essential amino acid coverage against WHO/FAO adult mg/kg targets
    - Key vitamin, mineral, fiber, and omega-3 coverage
    - Actionable list of potential nutrient gaps (< 75% of daily reference)
    """
    weekly_totals = _empty_nutrient_totals()
    meal_summaries = []
    active_meal_count = 0

    for meal in meals:
        meal_nutrients = calculate_meal_nutrients(meal)
        meal_summaries.append(
            {
                "meal": meal,
                "ingredients": list(meal.ingredients.all()),
                "calories_kcal": round(meal_nutrients["calories_kcal"]),
                "protein_g": round(meal_nutrients["protein_g"], 1),
                "carbs_g": round(meal_nutrients["carbs_g"], 1),
                "fat_g": round(meal_nutrients["fat_g"], 1),
                "fiber_g": round(meal_nutrients["fiber_g"], 1),
                "omega3_g": round(meal_nutrients["omega3_g"], 2),
            }
        )

        if not meal.is_active:
            continue

        active_meal_count += 1
        freq = float(meal.times_per_week)

        weekly_totals["calories_kcal"] += meal_nutrients["calories_kcal"] * freq
        weekly_totals["protein_g"] += meal_nutrients["protein_g"] * freq
        weekly_totals["carbs_g"] += meal_nutrients["carbs_g"] * freq
        weekly_totals["fat_g"] += meal_nutrients["fat_g"] * freq
        weekly_totals["saturated_fat_g"] += meal_nutrients["saturated_fat_g"] * freq
        weekly_totals["fiber_g"] += meal_nutrients["fiber_g"] * freq
        weekly_totals["omega3_g"] += meal_nutrients["omega3_g"] * freq
        weekly_totals["omega6_g"] += meal_nutrients["omega6_g"] * freq

        for key, _, _ in ESSENTIAL_AMINO_ACIDS:
            weekly_totals["amino_acids_mg"][key] += meal_nutrients["amino_acids_mg"][key] * freq

        for key, _, _, _, _ in MICRONUTRIENT_TARGETS:
            weekly_totals["micronutrients"][key] += meal_nutrients["micronutrients"][key] * freq

    ref_weight_kg, weight_source = _determine_reference_weight_kg(latest_weight_kg, profile)
    protein_target_g, protein_reason = _determine_protein_target_g(ref_weight_kg, profile)

    daily_calories = round(weekly_totals["calories_kcal"] / 7.0)
    daily_protein = round(weekly_totals["protein_g"] / 7.0, 1)
    daily_carbs = round(weekly_totals["carbs_g"] / 7.0, 1)
    daily_fat = round(weekly_totals["fat_g"] / 7.0, 1)
    daily_sat_fat = round(weekly_totals["saturated_fat_g"] / 7.0, 1)
    daily_fiber = round(weekly_totals["fiber_g"] / 7.0, 1)
    daily_omega3 = round(weekly_totals["omega3_g"] / 7.0, 2)
    daily_omega6 = round(weekly_totals["omega6_g"] / 7.0, 2)

    protein_pct = round((daily_protein / protein_target_g) * 100) if protein_target_g > 0 else 0
    fiber_target_g = 30.0
    fiber_pct = round((daily_fiber / fiber_target_g) * 100)
    omega3_target_g = 1.6
    omega3_pct = round((daily_omega3 / omega3_target_g) * 100)

    # Essential amino acids breakdown
    amino_rows = []
    low_amino_names = []
    for key, label, mg_per_kg in ESSENTIAL_AMINO_ACIDS:
        daily_val = round(weekly_totals["amino_acids_mg"][key] / 7.0)
        target_val = round(mg_per_kg * ref_weight_kg)
        pct = round((daily_val / target_val) * 100) if target_val > 0 else 0
        status = _coverage_status(pct)
        if status == "low":
            low_amino_names.append(label)
        amino_rows.append(
            {
                "key": key,
                "label": label,
                "daily_value": daily_val,
                "target_value": target_val,
                "unit": "mg",
                "percent": pct,
                "bar_percent": min(100, pct),
                "status": status,
            }
        )

    # Vitamins & minerals breakdown
    vitamin_rows = []
    mineral_rows = []
    low_micro_names = []
    for key, label, unit, target_val, group in MICRONUTRIENT_TARGETS:
        raw_daily = weekly_totals["micronutrients"][key] / 7.0
        if target_val < 20:
            daily_val = round(raw_daily, 1)
        else:
            daily_val = round(raw_daily)
        pct = round((raw_daily / target_val) * 100) if target_val > 0 else 0
        status = _coverage_status(pct)
        if status == "low":
            low_micro_names.append(label)
        row = {
            "key": key,
            "label": label,
            "daily_value": daily_val,
            "target_value": target_val if target_val < 20 else round(target_val),
            "unit": unit,
            "percent": pct,
            "bar_percent": min(100, pct),
            "status": status,
        }
        if group == "Vitamins":
            vitamin_rows.append(row)
        else:
            mineral_rows.append(row)

    # Key fats & fiber targets
    fat_fiber_rows = [
        {
            "label": "Dietary Fiber",
            "daily_value": daily_fiber,
            "target_value": 30,
            "unit": "g",
            "percent": fiber_pct,
            "bar_percent": min(100, fiber_pct),
            "status": _coverage_status(fiber_pct),
        },
        {
            "label": "Omega-3 (ALA)",
            "daily_value": daily_omega3,
            "target_value": omega3_target_g,
            "unit": "g",
            "percent": omega3_pct,
            "bar_percent": min(100, omega3_pct),
            "status": _coverage_status(omega3_pct),
        },
    ]

    # Collect top potential gaps to highlight
    potential_gaps = []
    if active_meal_count > 0:
        if protein_pct < 75:
            potential_gaps.append(f"Protein ({protein_pct}%)")
        if fiber_pct < 75:
            potential_gaps.append(f"Fiber ({fiber_pct}%)")
        if omega3_pct < 75:
            potential_gaps.append(f"Omega-3 ({omega3_pct}%)")
        for row in amino_rows:
            if row["status"] == "low":
                potential_gaps.append(f"{row['label']} ({row['percent']}%)")
        for row in vitamin_rows + mineral_rows:
            if row["status"] == "low":
                potential_gaps.append(f"{row['label']} ({row['percent']}%)")

    amino_complete = active_meal_count > 0 and len(low_amino_names) == 0

    return {
        "active_meal_count": active_meal_count,
        "total_meal_count": len(meal_summaries),
        "meal_summaries": meal_summaries,
        "reference_weight_kg": round(ref_weight_kg, 1),
        "weight_source": weight_source,
        "protein_target_g": protein_target_g,
        "protein_reason": protein_reason,
        "protein_percent": protein_pct,
        "protein_bar_percent": min(100, protein_pct),
        "protein_status": _coverage_status(protein_pct),
        "daily": {
            "calories_kcal": daily_calories,
            "protein_g": daily_protein,
            "carbs_g": daily_carbs,
            "fat_g": daily_fat,
            "saturated_fat_g": daily_sat_fat,
            "fiber_g": daily_fiber,
            "omega3_g": daily_omega3,
            "omega6_g": daily_omega6,
        },
        "weekly": {
            "calories_kcal": round(weekly_totals["calories_kcal"]),
            "protein_g": round(weekly_totals["protein_g"]),
            "carbs_g": round(weekly_totals["carbs_g"]),
            "fat_g": round(weekly_totals["fat_g"]),
            "fiber_g": round(weekly_totals["fiber_g"]),
        },
        "amino_rows": amino_rows,
        "amino_complete": amino_complete,
        "low_amino_names": low_amino_names,
        "vitamin_rows": vitamin_rows,
        "mineral_rows": mineral_rows,
        "low_micro_names": low_micro_names,
        "fat_fiber_rows": fat_fiber_rows,
        "potential_gaps": potential_gaps,
    }
