from django.contrib import admin, messages
from django.shortcuts import redirect
from django.urls import path

from nutrition.models import FoodItem, Meal, MealIngredient
from nutrition.services import sync_core_foods


class MealIngredientInline(admin.TabularInline):
    model = MealIngredient
    extra = 1
    fields = ("order", "food_item", "servings")
    ordering = ("order",)


@admin.register(FoodItem)
class FoodItemAdmin(admin.ModelAdmin):
    change_list_template = "admin/nutrition/fooditem/change_list.html"
    list_display = (
        "name",
        "slug",
        "category",
        "values_per_serving",
        "default_serving_g",
        "calories_kcal",
        "protein_g",
        "omega3_g",
        "is_core",
    )
    list_filter = ("category", "is_core", "values_per_serving")
    search_fields = ("name", "slug", "category", "source_notes")

    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path(
                "sync-core/",
                self.admin_site.admin_view(self.sync_core_view),
                name="nutrition_fooditem_sync_core",
            ),
        ]
        return custom_urls + urls

    def sync_core_view(self, request):
        if request.method == "POST":
            result = sync_core_foods()
            self.message_user(
                request,
                f"Core foods synced from JSON: {result['created']} created, "
                f"{result['updated']} updated ({result['total']} total).",
                level=messages.SUCCESS,
            )
        return redirect("admin:nutrition_fooditem_changelist")


@admin.register(Meal)
class MealAdmin(admin.ModelAdmin):
    list_display = ("name", "user", "meal_type", "times_per_week", "is_active", "ingredient_count", "updated_at")
    list_filter = ("meal_type", "is_active", "times_per_week")
    search_fields = ("name", "notes", "user__username")
    inlines = [MealIngredientInline]


@admin.register(MealIngredient)
class MealIngredientAdmin(admin.ModelAdmin):
    list_display = ("meal", "food_item", "servings", "order")
    list_filter = ("meal",)
    search_fields = ("meal__name", "food_item__name")
