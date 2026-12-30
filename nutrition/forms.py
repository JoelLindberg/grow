from decimal import Decimal

from django import forms
from django.utils.text import slugify

from nutrition.models import FoodItem, Meal, MealIngredient
from nutrition.services import MICRONUTRIENT_TARGETS


class FlexibleDecimalField(forms.DecimalField):
    """
    DecimalField that accepts both comma (',') and dot ('.') as the decimal separator.
    """

    def to_python(self, value):
        if isinstance(value, str):
            value = value.strip().replace(",", ".")
        return super().to_python(value)


class MealForm(forms.ModelForm):
    """
    Form for creating and editing a recurring weekly meal.
    """

    class Meta:
        model = Meal
        fields = ["name", "meal_type", "times_per_week", "is_active", "notes"]
        widgets = {
            "name": forms.TextInput(
                attrs={
                    "class": "input-gym",
                    "placeholder": "e.g., Morning Oats, Tofu Lunch Bowl, Daily Supplements",
                    "autocomplete": "off",
                    "required": True,
                }
            ),
            "meal_type": forms.Select(
                attrs={
                    "class": "input-gym cursor-pointer",
                }
            ),
            "times_per_week": forms.NumberInput(
                attrs={
                    "class": "input-gym text-center font-semibold",
                    "min": 1,
                    "max": 7,
                }
            ),
            "notes": forms.Textarea(
                attrs={
                    "class": "input-gym resize-none",
                    "rows": 2,
                    "placeholder": "Optional notes (e.g., quick weekday breakfast)...",
                }
            ),
        }

    def clean_times_per_week(self):
        val = self.cleaned_data.get("times_per_week")
        if val is None or val < 1 or val > 7:
            raise forms.ValidationError("Times per week must be between 1 and 7.")
        return val


class MealIngredientForm(forms.ModelForm):
    """
    Form for adding or adjusting an ingredient in a weekly meal using rough servings.
    """

    servings = FlexibleDecimalField(
        max_digits=5,
        decimal_places=2,
        initial=Decimal("1"),
        widget=forms.TextInput(
            attrs={
                "class": "input-gym text-center font-semibold text-base",
                "inputmode": "decimal",
                "autocomplete": "off",
            }
        ),
    )

    class Meta:
        model = MealIngredient
        fields = ["food_item", "servings"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["food_item"].queryset = FoodItem.objects.all().order_by("category", "name")

    def clean_servings(self):
        val = self.cleaned_data.get("servings")
        if val is None or val <= 0:
            raise forms.ValidationError("Servings must be greater than 0.")
        if val > 20:
            raise forms.ValidationError("Servings must be 20 or less.")
        return val


class CustomFoodItemForm(forms.ModelForm):
    """
    Create or edit a custom food or supplement (is_core=False).
    - Whole foods: values entered per 100g with a typical serving weight in grams.
    - Supplements: values entered directly per 1 serving (e.g., 1 tablet or 1 capsule)
      so users can copy numbers straight from their supplement label.
    Supports all macros, fats (including Omega-3/6), and all 14 tracked vitamins & minerals.
    """

    default_serving_g = forms.IntegerField(
        required=False,
        min_value=1,
        max_value=2000,
        initial=100,
        widget=forms.NumberInput(attrs={"class": "input-gym", "min": 1, "max": 2000}),
    )
    calories_kcal = FlexibleDecimalField(
        max_digits=7,
        decimal_places=1,
        required=False,
        initial=Decimal("0"),
        widget=forms.TextInput(attrs={"class": "input-gym", "inputmode": "decimal", "placeholder": "0"}),
    )
    protein_g = FlexibleDecimalField(
        max_digits=6,
        decimal_places=2,
        required=False,
        initial=Decimal("0"),
        widget=forms.TextInput(attrs={"class": "input-gym", "inputmode": "decimal", "placeholder": "0"}),
    )
    carbs_g = FlexibleDecimalField(
        max_digits=6,
        decimal_places=2,
        required=False,
        initial=Decimal("0"),
        widget=forms.TextInput(attrs={"class": "input-gym", "inputmode": "decimal", "placeholder": "0"}),
    )
    fat_g = FlexibleDecimalField(
        max_digits=6,
        decimal_places=2,
        required=False,
        initial=Decimal("0"),
        widget=forms.TextInput(attrs={"class": "input-gym", "inputmode": "decimal", "placeholder": "0"}),
    )
    saturated_fat_g = FlexibleDecimalField(
        max_digits=6,
        decimal_places=2,
        required=False,
        initial=Decimal("0"),
        widget=forms.TextInput(attrs={"class": "input-gym", "inputmode": "decimal", "placeholder": "0"}),
    )
    fiber_g = FlexibleDecimalField(
        max_digits=6,
        decimal_places=2,
        required=False,
        initial=Decimal("0"),
        widget=forms.TextInput(attrs={"class": "input-gym", "inputmode": "decimal", "placeholder": "0"}),
    )
    omega3_g = FlexibleDecimalField(
        max_digits=6,
        decimal_places=3,
        required=False,
        initial=Decimal("0"),
        widget=forms.TextInput(
            attrs={"class": "input-gym", "inputmode": "decimal", "placeholder": "e.g., 0,5 for 500 mg"}
        ),
    )
    omega6_g = FlexibleDecimalField(
        max_digits=6,
        decimal_places=3,
        required=False,
        initial=Decimal("0"),
        widget=forms.TextInput(attrs={"class": "input-gym", "inputmode": "decimal", "placeholder": "0"}),
    )

    class Meta:
        model = FoodItem
        fields = [
            "name",
            "category",
            "values_per_serving",
            "default_serving_g",
            "default_serving_label",
            "calories_kcal",
            "protein_g",
            "carbs_g",
            "fat_g",
            "saturated_fat_g",
            "fiber_g",
            "omega3_g",
            "omega6_g",
            "source_notes",
        ]
        widgets = {
            "name": forms.TextInput(
                attrs={
                    "class": "input-gym",
                    "placeholder": "e.g., Vegan Multivitamin, Algae Omega-3, My Soy Yogurt",
                    "autocomplete": "off",
                    "required": True,
                }
            ),
            "category": forms.Select(attrs={"class": "input-gym cursor-pointer"}),
            "default_serving_label": forms.TextInput(
                attrs={
                    "class": "input-gym",
                    "placeholder": "e.g., 1 tablet, 1 capsule, or 1 bowl (~150g)",
                }
            ),
            "source_notes": forms.TextInput(
                attrs={
                    "class": "input-gym",
                    "placeholder": "Optional brand or label notes...",
                }
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        existing_micros = {}
        if self.instance and self.instance.pk and self.instance.micronutrients:
            existing_micros = self.instance.micronutrients

        for key, label, unit, _, _ in MICRONUTRIENT_TARGETS:
            initial_val = existing_micros.get(key)
            if initial_val is not None and float(initial_val) != 0:
                formatted = f"{float(initial_val):.2f}".rstrip("0").rstrip(".")
            else:
                formatted = ""
            self.fields[key] = FlexibleDecimalField(
                max_digits=8,
                decimal_places=2,
                required=False,
                label=f"{label} ({unit})",
                initial=formatted,
                widget=forms.TextInput(
                    attrs={
                        "class": "input-gym",
                        "inputmode": "decimal",
                        "placeholder": "0",
                        "autocomplete": "off",
                    }
                ),
            )

    def get_vitamin_fields(self):
        result = []
        for key, _, _, _, group in MICRONUTRIENT_TARGETS:
            if group == "Vitamins":
                result.append(self[key])
        return result

    def get_mineral_fields(self):
        result = []
        for key, _, _, _, group in MICRONUTRIENT_TARGETS:
            if group == "Minerals":
                result.append(self[key])
        return result

    def _zero_if_empty(self, field_name):
        val = self.cleaned_data.get(field_name)
        if val is None:
            return Decimal("0")
        if val < 0:
            raise forms.ValidationError("Value cannot be negative.")
        return val

    def clean_calories_kcal(self):
        return self._zero_if_empty("calories_kcal")

    def clean_protein_g(self):
        return self._zero_if_empty("protein_g")

    def clean_carbs_g(self):
        return self._zero_if_empty("carbs_g")

    def clean_fat_g(self):
        return self._zero_if_empty("fat_g")

    def clean_saturated_fat_g(self):
        return self._zero_if_empty("saturated_fat_g")

    def clean_fiber_g(self):
        return self._zero_if_empty("fiber_g")

    def clean_omega3_g(self):
        return self._zero_if_empty("omega3_g")

    def clean_omega6_g(self):
        return self._zero_if_empty("omega6_g")

    def clean(self):
        cleaned = super().clean()
        for key, _, _, _, _ in MICRONUTRIENT_TARGETS:
            val = cleaned.get(key)
            if val is not None and val < 0:
                self.add_error(key, "Value cannot be negative.")
        return cleaned

    def save(self, commit=True):
        instance = super().save(commit=False)
        instance.is_core = False

        if instance.values_per_serving:
            instance.default_serving_g = 100
            if not instance.default_serving_label:
                instance.default_serving_label = "1 tablet / capsule"
        else:
            if not instance.default_serving_g:
                instance.default_serving_g = 100
            if not instance.default_serving_label:
                instance.default_serving_label = f"1 serving (~{instance.default_serving_g}g)"

        micros = {}
        for key, _, _, _, _ in MICRONUTRIENT_TARGETS:
            val = self.cleaned_data.get(key)
            if val is not None and val > 0:
                micros[key] = float(val)
            else:
                micros[key] = 0
        instance.micronutrients = micros

        if not instance.slug:
            base_slug = slugify(instance.name) or "custom-food"
            candidate = f"custom-{base_slug}"
            counter = 1
            while FoodItem.objects.filter(slug=candidate).exclude(pk=instance.pk).exists():
                counter += 1
                candidate = f"custom-{base_slug}-{counter}"
            instance.slug = candidate

        if commit:
            instance.save()
        return instance
