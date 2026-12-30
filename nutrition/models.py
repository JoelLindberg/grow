from decimal import Decimal

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class FoodItem(models.Model):
    """
    Nutritional catalog entry for a plant-based food or ingredient.
    Nutrient values are stored per 100g, along with a typical rough serving size
    so weekly meal planning stays relaxed and avoids strict gram micromanagement.
    """

    CATEGORY_CHOICES = [
        ("Grains & Starches", "Grains & Starches"),
        ("Legumes & Soy", "Legumes & Soy"),
        ("Vegetables", "Vegetables"),
        ("Fruits & Berries", "Fruits & Berries"),
        ("Nuts & Seeds", "Nuts & Seeds"),
        ("Oils & Fats", "Oils & Fats"),
        ("Plant Milks", "Plant Milks"),
        ("Protein & Yeast", "Protein & Yeast"),
        ("Supplements", "Supplements"),
        ("Fermented & Condiments", "Fermented & Condiments"),
        ("Other", "Other"),
    ]

    slug = models.SlugField(
        max_length=120,
        unique=True,
        null=True,
        blank=True,
        help_text="Stable identifier for repo-managed core foods so names can be updated without creating duplicates.",
    )
    name = models.CharField(max_length=120, unique=True)
    category = models.CharField(
        max_length=50,
        choices=CATEGORY_CHOICES,
        default="Other",
        db_index=True,
    )
    is_core = models.BooleanField(
        default=False,
        db_index=True,
        help_text="True for repo-managed core foods; False for custom user foods.",
    )

    # Typical rough portion for relaxed meal planning
    values_per_serving = models.BooleanField(
        default=False,
        help_text="True for supplements/items where nutrient values are entered per 1 serving (e.g., 1 tablet or capsule) instead of per 100g.",
    )
    default_serving_g = models.PositiveIntegerField(
        default=100,
        help_text="Approximate weight in grams for one typical serving (e.g., 80g for a bowl of oats).",
    )
    default_serving_label = models.CharField(
        max_length=80,
        blank=True,
        default="1 serving (~100g)",
        help_text="Human-readable rough portion label (e.g., '1 bowl (~80g)', '1 tbsp (~15g)').",
    )

    # Macronutrients, fiber & fats per 100g
    calories_kcal = models.DecimalField(max_digits=7, decimal_places=1, default=Decimal("0"))
    protein_g = models.DecimalField(max_digits=6, decimal_places=2, default=Decimal("0"))
    carbs_g = models.DecimalField(max_digits=6, decimal_places=2, default=Decimal("0"))
    fat_g = models.DecimalField(max_digits=6, decimal_places=2, default=Decimal("0"))
    saturated_fat_g = models.DecimalField(max_digits=6, decimal_places=2, default=Decimal("0"))
    fiber_g = models.DecimalField(max_digits=6, decimal_places=2, default=Decimal("0"))
    omega3_g = models.DecimalField(max_digits=6, decimal_places=3, default=Decimal("0"))
    omega6_g = models.DecimalField(max_digits=6, decimal_places=3, default=Decimal("0"))

    # Essential amino acids per 100g (in milligrams)
    # Keys: histidine, isoleucine, leucine, lysine, methionine, phenylalanine, threonine, tryptophan, valine
    amino_acids_mg = models.JSONField(
        default=dict,
        blank=True,
        help_text="Essential amino acids in mg per 100g.",
    )

    # Key vitamins & minerals per 100g
    # Keys: vitamin_a_mcg, vitamin_c_mg, vitamin_d_mcg, vitamin_e_mg, vitamin_k_mcg,
    #       vitamin_b12_mcg, folate_mcg, calcium_mg, iron_mg, magnesium_mg, zinc_mg,
    #       potassium_mg, selenium_mcg, iodine_mcg
    micronutrients = models.JSONField(
        default=dict,
        blank=True,
        help_text="Key vitamins and minerals per 100g.",
    )

    source_notes = models.CharField(
        max_length=200,
        blank=True,
        default="",
        help_text="Optional data source reference (e.g., USDA FoodData Central).",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["category", "name"]
        verbose_name = "Food Item"
        verbose_name_plural = "Food Items"

    def __str__(self):
        return f"{self.name} ({self.category})"

    @property
    def serving_factor(self):
        if self.values_per_serving:
            return 1.0
        return float(self.default_serving_g) / 100.0

    @property
    def serving_calories(self):
        return round(float(self.calories_kcal) * self.serving_factor, 1)

    @property
    def serving_protein(self):
        return round(float(self.protein_g) * self.serving_factor, 1)


class Meal(models.Model):
    """
    A recurring meal in the user's weekly nutrition estimate (e.g. 'Morning Oats',
    'Tofu Sweet Potato Bowl', 'Protein Shake').
    Rather than scheduling exact times of day, each meal simply records how many
    times per week (1x-7x) the user roughly eats it.
    """

    MEAL_TYPE_CHOICES = [
        ("breakfast", "Breakfast"),
        ("lunch", "Lunch"),
        ("dinner", "Dinner"),
        ("snack", "Snack"),
        ("shake", "Shake / Drink"),
        ("supplement", "Supplements"),
        ("other", "Other"),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="meals",
    )
    name = models.CharField(max_length=100)
    meal_type = models.CharField(
        max_length=20,
        choices=MEAL_TYPE_CHOICES,
        default="other",
        db_index=True,
    )
    times_per_week = models.PositiveSmallIntegerField(
        default=7,
        validators=[MinValueValidator(1), MaxValueValidator(7)],
        help_text="Approximate number of times per week this meal is eaten (1 to 7).",
    )
    is_active = models.BooleanField(
        default=True,
        help_text="Include this meal in the weekly nutritional estimate.",
    )
    notes = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["meal_type", "name"]
        verbose_name = "Weekly Meal"
        verbose_name_plural = "Weekly Meals"

    def __str__(self):
        return f"{self.name} ({self.times_per_week}x/week) - {self.user.username}"

    @property
    def frequency_display(self):
        if self.times_per_week == 7:
            return "7x / week (Daily)"
        return f"{self.times_per_week}x / week"

    @property
    def short_frequency_display(self):
        if self.times_per_week == 7:
            return "7x/wk · Daily"
        return f"{self.times_per_week}x/wk"

    @property
    def ingredient_count(self):
        return self.ingredients.count()


class MealIngredient(models.Model):
    """
    A food item included in a weekly meal using a rough serving multiplier
    (default 1 serving of the food's typical portion).
    """

    meal = models.ForeignKey(
        Meal,
        on_delete=models.CASCADE,
        related_name="ingredients",
    )
    food_item = models.ForeignKey(
        FoodItem,
        on_delete=models.CASCADE,
        related_name="meal_ingredients",
    )
    servings = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal("1.00"),
        help_text="Rough number of typical servings (e.g., 1 = typical serving, 0.5 = half, 2 = double).",
    )
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["order", "id"]
        verbose_name = "Meal Ingredient"
        verbose_name_plural = "Meal Ingredients"

    def __str__(self):
        return f"{self.meal.name} - {self.food_item.name} ({self.servings}x)"

    @property
    def estimated_grams(self):
        if self.food_item.values_per_serving:
            return None
        return round(float(self.servings) * float(self.food_item.default_serving_g))

    @property
    def factor_per_100g(self):
        if self.food_item.values_per_serving:
            return float(self.servings)
        return (float(self.servings) * float(self.food_item.default_serving_g)) / 100.0

    @property
    def estimated_calories(self):
        return round(float(self.food_item.calories_kcal) * self.factor_per_100g)

    @property
    def estimated_protein(self):
        return round(float(self.food_item.protein_g) * self.factor_per_100g, 1)
