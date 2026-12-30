from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import models
from django.http import HttpResponse, HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from accounts.models import UserProfile
from nutrition.forms import CustomFoodItemForm, MealForm, MealIngredientForm
from nutrition.models import FoodItem, Meal, MealIngredient
from nutrition.services import (
    MICRONUTRIENT_TARGETS,
    build_weekly_nutrition_summary,
    calculate_meal_nutrients,
)
from workouts.models import WeightEntry

MEAL_TYPE_ORDER = {
    "breakfast": 0,
    "lunch": 1,
    "dinner": 2,
    "snack": 3,
    "shake": 4,
    "supplement": 5,
    "other": 6,
}


def _get_ordered_user_meals(user):
    meals = list(
        Meal.objects.filter(user=user)
        .prefetch_related("ingredients__food_item")
    )
    meals.sort(key=lambda m: (MEAL_TYPE_ORDER.get(m.meal_type, 99), m.name.lower(), m.id))
    return meals


def _get_latest_weight_kg(user):
    entry = WeightEntry.objects.filter(user=user).order_by("-recorded_at", "-id").first()
    if entry is not None:
        return entry.weight_kg
    return None


def _build_meal_snapshot(meal):
    totals = calculate_meal_nutrients(meal)
    return {
        "calories_kcal": round(totals["calories_kcal"]),
        "protein_g": round(totals["protein_g"], 1),
        "carbs_g": round(totals["carbs_g"], 1),
        "fat_g": round(totals["fat_g"], 1),
        "fiber_g": round(totals["fiber_g"], 1),
        "omega3_g": round(totals["omega3_g"], 2),
    }


def _build_available_foods_data():
    foods = FoodItem.objects.all().order_by("category", "name")
    result = []
    for f in foods:
        result.append(
            {
                "id": f.id,
                "name": f.name,
                "category": f.category,
                "label": f"{f.name} ({f.category})",
                "default_serving_g": f.default_serving_g,
                "default_serving_label": f.default_serving_label,
                "values_per_serving": f.values_per_serving,
                "serving_calories": f.serving_calories,
                "serving_protein": f.serving_protein,
                "is_core": f.is_core,
            }
        )
    return result


@login_required
def nutrition_overview(request):
    """
    Weekly Nutrition Overview:
    - Shows relaxed weekly meal plan (each meal with 1x-7x/week frequency)
    - Estimates daily averages and weekly totals
    - Highlights potential gaps across essential amino acids, vitamins, minerals, fiber, and omega-3
    """
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    meals = _get_ordered_user_meals(request.user)
    latest_weight_kg = _get_latest_weight_kg(request.user)
    summary = build_weekly_nutrition_summary(
        meals,
        profile=profile,
        latest_weight_kg=latest_weight_kg,
    )

    return render(
        request,
        "nutrition/overview.html",
        {
            "profile": profile,
            "summary": summary,
            "food_count": FoodItem.objects.count(),
        },
    )


@login_required
def meal_create(request):
    """
    Create a new recurring weekly meal and redirect into the meal editor
    so ingredients can be added right away.
    """
    if request.method == "POST":
        form = MealForm(request.POST)
        if form.is_valid():
            meal = form.save(commit=False)
            meal.user = request.user
            meal.save()
            messages.success(
                request,
                f"Meal '{meal.name}' created. Now add your rough ingredients below.",
            )
            return redirect("nutrition:meal_edit", meal_id=meal.id)
    else:
        form = MealForm(initial={"times_per_week": 7, "is_active": True})

    return render(
        request,
        "nutrition/meal_create.html",
        {
            "form": form,
            "frequency_choices": list(range(1, 8)),
        },
    )


@login_required
def meal_edit(request, meal_id):
    """
    Edit a recurring weekly meal:
    - Update name, meal type, notes, or weekly frequency (1x-7x auto-saves via HTMX)
    - Add, adjust serving size, or remove ingredients via HTMX
    """
    meal = get_object_or_404(Meal, id=meal_id, user=request.user)

    if request.method == "POST":
        form = MealForm(request.POST, instance=meal)
        if form.is_valid():
            meal = form.save()
            if request.htmx:
                return HttpResponse(
                    f'<span class="text-xs font-semibold text-[var(--status-success)]">&#10003; Saved</span>'
                    f'<span id="meal-frequency-badge-{meal.id}" hx-swap-oob="innerHTML">{meal.frequency_display}</span>'
                )
            messages.success(request, f"Updated '{meal.name}'.")
            return redirect("nutrition:meal_edit", meal_id=meal.id)
        if request.htmx:
            return HttpResponseBadRequest("Invalid meal update.")
    else:
        form = MealForm(instance=meal)

    ingredients = list(
        meal.ingredients.select_related("food_item").order_by("order", "id")
    )
    snapshot = _build_meal_snapshot(meal)
    available_foods_data = _build_available_foods_data()

    return render(
        request,
        "nutrition/meal_editor.html",
        {
            "meal": meal,
            "meal_form": form,
            "ingredients": ingredients,
            "snapshot": snapshot,
            "available_foods_data": available_foods_data,
            "frequency_choices": list(range(1, 8)),
        },
    )


@login_required
@require_POST
def meal_delete(request, meal_id):
    """Delete a weekly meal belonging to the current user."""
    meal = get_object_or_404(Meal, id=meal_id, user=request.user)
    meal_name = meal.name
    meal.delete()
    messages.success(request, f"Deleted meal '{meal_name}'.")
    return redirect("nutrition:overview")


@login_required
@require_POST
def meal_toggle_active(request, meal_id):
    """Toggle whether a meal is included in the weekly nutrition estimate."""
    meal = get_object_or_404(Meal, id=meal_id, user=request.user)
    meal.is_active = not meal.is_active
    meal.save(update_fields=["is_active", "updated_at"])
    status_word = "included in" if meal.is_active else "paused from"
    messages.success(request, f"'{meal.name}' is now {status_word} your weekly estimate.")
    return redirect("nutrition:overview")


@login_required
@require_POST
def ingredient_add(request, meal_id):
    """Add an ingredient to a weekly meal (HTMX partial swap + OOB meal nutrient update)."""
    meal = get_object_or_404(Meal, id=meal_id, user=request.user)
    form = MealIngredientForm(request.POST)

    if form.is_valid():
        ingredient = form.save(commit=False)
        ingredient.meal = meal
        # Place newly added ingredients at the top of the list (same UX as Workout Editor)
        meal.ingredients.update(order=models.F("order") + 1)
        ingredient.order = 0
        ingredient.save()

        if request.htmx:
            ingredients = list(
                meal.ingredients.select_related("food_item").order_by("order", "id")
            )
            snapshot = _build_meal_snapshot(meal)
            return render(
                request,
                "nutrition/partials/ingredient_list.html",
                {
                    "meal": meal,
                    "ingredients": ingredients,
                    "snapshot": snapshot,
                    "include_snapshot_oob": True,
                },
            )
        messages.success(request, f"Added {ingredient.food_item.name} to '{meal.name}'.")
    else:
        if request.htmx:
            return HttpResponseBadRequest("Please select a valid food item and serving size.")
        messages.error(request, "Could not add ingredient. Please check the selected food and serving.")

    return redirect("nutrition:meal_edit", meal_id=meal.id)


@login_required
@require_POST
def ingredient_update(request, meal_id, ingredient_id):
    """Adjust the rough serving multiplier of an ingredient in a meal."""
    meal = get_object_or_404(Meal, id=meal_id, user=request.user)
    ingredient = get_object_or_404(MealIngredient, id=ingredient_id, meal=meal)

    form = MealIngredientForm(
        {
            "food_item": ingredient.food_item_id,
            "servings": request.POST.get("servings", "1"),
        },
        instance=ingredient,
    )
    if form.is_valid():
        form.save()
        if request.htmx:
            ingredients = list(
                meal.ingredients.select_related("food_item").order_by("order", "id")
            )
            snapshot = _build_meal_snapshot(meal)
            return render(
                request,
                "nutrition/partials/ingredient_list.html",
                {
                    "meal": meal,
                    "ingredients": ingredients,
                    "snapshot": snapshot,
                    "include_snapshot_oob": True,
                },
            )
        messages.success(request, f"Updated {ingredient.food_item.name} portion.")
    else:
        if request.htmx:
            return HttpResponseBadRequest("Invalid serving value.")
        messages.error(request, "Serving size must be between 0.1 and 20.")

    return redirect("nutrition:meal_edit", meal_id=meal.id)


@login_required
@require_POST
def ingredient_delete(request, meal_id, ingredient_id):
    """Remove an ingredient from a weekly meal."""
    meal = get_object_or_404(Meal, id=meal_id, user=request.user)
    ingredient = get_object_or_404(MealIngredient, id=ingredient_id, meal=meal)
    food_name = ingredient.food_item.name
    ingredient.delete()

    if request.htmx:
        ingredients = list(
            meal.ingredients.select_related("food_item").order_by("order", "id")
        )
        snapshot = _build_meal_snapshot(meal)
        return render(
            request,
            "nutrition/partials/ingredient_list.html",
            {
                "meal": meal,
                "ingredients": ingredients,
                "snapshot": snapshot,
                "include_snapshot_oob": True,
            },
        )

    messages.success(request, f"Removed {food_name} from '{meal.name}'.")
    return redirect("nutrition:meal_edit", meal_id=meal.id)


def _summarize_food_highlights(food):
    """Build short human-readable highlights for supplements or fortified items."""
    highlights = []
    if float(food.omega3_g) > 0:
        val = f"{float(food.omega3_g):.3f}".rstrip("0").rstrip(".")
        highlights.append(f"Omega-3 {val}g")
    micros = food.micronutrients or {}
    for key, label, unit, _, _ in MICRONUTRIENT_TARGETS:
        raw = micros.get(key)
        if raw is not None and float(raw) > 0:
            val = f"{float(raw):.1f}".rstrip("0").rstrip(".")
            highlights.append(f"{label} {val}{unit}")
    return highlights


@login_required
def food_catalog(request):
    """
    Browse the core + custom plant-based food & supplement database.
    Also accepts POST directly for backward compatibility.
    """
    if request.method == "POST":
        form = CustomFoodItemForm(request.POST)
        if form.is_valid():
            food = form.save()
            messages.success(request, f"'{food.name}' added to your food catalog.")
            return redirect("nutrition:food_catalog")
    else:
        form = CustomFoodItemForm(initial={"default_serving_g": 100})

    foods = list(FoodItem.objects.all().order_by("category", "name"))
    foods_data = []
    categories = []
    for f in foods:
        if f.category not in categories:
            categories.append(f.category)
        foods_data.append(
            {
                "id": f.id,
                "name": f.name,
                "category": f.category,
                "is_core": f.is_core,
                "values_per_serving": f.values_per_serving,
                "default_serving_g": f.default_serving_g,
                "default_serving_label": f.default_serving_label,
                "calories_kcal": float(f.calories_kcal),
                "protein_g": float(f.protein_g),
                "carbs_g": float(f.carbs_g),
                "fat_g": float(f.fat_g),
                "fiber_g": float(f.fiber_g),
                "omega3_g": float(f.omega3_g),
                "serving_calories": f.serving_calories,
                "serving_protein": f.serving_protein,
                "highlights": _summarize_food_highlights(f) if (f.category == "Supplements" or f.values_per_serving) else [],
                "source_notes": f.source_notes,
            }
        )

    return render(
        request,
        "nutrition/food_catalog.html",
        {
            "foods_data": foods_data,
            "categories": categories,
            "total_foods": len(foods_data),
            "core_count": sum(1 for f in foods if f.is_core),
            "custom_count": sum(1 for f in foods if not f.is_core),
            "custom_form": form,
        },
    )


@login_required
def food_create(request):
    """
    Create a custom food (per 100g) or supplement (per 1 tablet/capsule)
    with full inputs for macros, fats/omega-3, vitamins, and minerals.
    """
    is_supplement_preset = request.GET.get("type") == "supplement"

    if request.method == "POST":
        form = CustomFoodItemForm(request.POST)
        if form.is_valid():
            food = form.save()
            messages.success(request, f"Added '{food.name}' to your catalog.")
            return redirect("nutrition:food_catalog")
    else:
        if is_supplement_preset:
            initial = {
                "category": "Supplements",
                "values_per_serving": True,
                "default_serving_g": 100,
                "default_serving_label": "1 tablet / capsule",
            }
        else:
            initial = {
                "category": "Other",
                "values_per_serving": False,
                "default_serving_g": 100,
            }
        form = CustomFoodItemForm(initial=initial)

    return render(
        request,
        "nutrition/food_form.html",
        {
            "form": form,
            "is_edit": False,
            "is_supplement_preset": is_supplement_preset,
        },
    )


@login_required
def food_edit(request, food_id):
    """Edit a custom user-created food or supplement (core foods cannot be edited here)."""
    food = get_object_or_404(FoodItem, id=food_id, is_core=False)

    if request.method == "POST":
        form = CustomFoodItemForm(request.POST, instance=food)
        if form.is_valid():
            food = form.save()
            messages.success(request, f"Updated '{food.name}'.")
            return redirect("nutrition:food_catalog")
    else:
        form = CustomFoodItemForm(instance=food)

    return render(
        request,
        "nutrition/food_form.html",
        {
            "form": form,
            "food": food,
            "is_edit": True,
            "is_supplement_preset": food.values_per_serving or food.category == "Supplements",
        },
    )


@login_required
@require_POST
def food_delete(request, food_id):
    """Delete a custom user-created food or supplement."""
    food = get_object_or_404(FoodItem, id=food_id, is_core=False)
    name = food.name
    food.delete()
    messages.success(request, f"Deleted custom item '{name}'.")
    return redirect("nutrition:food_catalog")
