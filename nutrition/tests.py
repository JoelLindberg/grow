from decimal import Decimal
import json
import tempfile
from pathlib import Path

from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from nutrition.models import FoodItem, Meal, MealIngredient
from nutrition.services import (
    build_weekly_nutrition_summary,
    sync_core_foods,
)


class CoreFoodSyncTests(TestCase):
    """Tests for syncing repo-managed core foods from JSON without touching custom foods."""

    def test_core_foods_are_seeded_by_migration(self):
        self.assertGreaterEqual(FoodItem.objects.filter(is_core=True).count(), 30)
        # Verify key user-requested ingredients exist in the core catalog
        expected_slugs = [
            "oats",
            "blueberries",
            "pumpkin-seeds",
            "chia-seeds",
            "rice-pea-protein-powder",
            "tofu",
            "sweet-potato",
            "fermented-cabbage",
            "olive-oil",
            "red-lentils",
            "potatoes",
            "broccoli",
            "tempeh",
            "brussels-sprouts",
            "banana",
            "oat-milk",
            "green-kale",
            "sunflower-seeds",
            "cashew-nuts",
            "iodized-salt",
        ]
        for slug in expected_slugs:
            self.assertTrue(
                FoodItem.objects.filter(slug=slug, is_core=True).exists(),
                f"Expected core food slug '{slug}' to be seeded.",
            )

    def test_sync_core_foods_updates_by_slug_and_preserves_custom_foods(self):
        custom = FoodItem.objects.create(
            slug="custom-my-bar",
            name="My Custom Protein Bar",
            category="Protein & Yeast",
            is_core=False,
            default_serving_g=60,
            default_serving_label="1 bar (~60g)",
            calories_kcal=Decimal("350"),
            protein_g=Decimal("25"),
        )

        with tempfile.TemporaryDirectory() as tmpdir:
            json_path = Path(tmpdir) / "foods.json"
            payload = [
                {
                    "slug": "oats",
                    "name": "Organic Rolled Oats",
                    "category": "Grains & Starches",
                    "default_serving_g": 85,
                    "default_serving_label": "1 bowl (~85g)",
                    "calories_kcal": 390,
                    "protein_g": 17.0,
                    "carbs_g": 66.0,
                    "fat_g": 7.0,
                    "fiber_g": 11.0,
                }
            ]
            json_path.write_text(json.dumps(payload), encoding="utf-8")

            result = sync_core_foods(json_path=json_path)
            self.assertEqual(result["updated"], 1)
            self.assertEqual(result["created"], 0)

        oats = FoodItem.objects.get(slug="oats")
        self.assertEqual(oats.name, "Organic Rolled Oats")
        self.assertEqual(oats.default_serving_g, 85)
        self.assertTrue(oats.is_core)

        custom.refresh_from_db()
        self.assertFalse(custom.is_core)
        self.assertEqual(custom.name, "My Custom Protein Bar")

    def test_sync_foods_management_command_runs_cleanly(self):
        call_command("sync_foods")
        self.assertTrue(FoodItem.objects.filter(slug="oats", is_core=True).exists())


class WeeklyNutritionCalculationTests(TestCase):
    """Tests for relaxed weekly meal nutrition estimation and gap detection."""

    def setUp(self):
        self.user = User.objects.create_user(
            username="plant_athlete",
            password="StrongPassword123!",
        )
        self.user.profile.height_cm = Decimal("180.0")
        self.user.profile.target_weight_kg = Decimal("80.00")
        self.user.profile.long_term_goals = ["muscle_gain"]
        self.user.profile.save()

    def test_weekly_estimate_with_user_example_meals(self):
        # Recreate the exact 5 meals from the product design example
        m1 = Meal.objects.create(user=self.user, name="Morning Oats", meal_type="breakfast", times_per_week=7)
        for slug in ["oats", "blueberries", "pumpkin-seeds", "chia-seeds", "rice-pea-protein-powder"]:
            MealIngredient.objects.create(meal=m1, food_item=FoodItem.objects.get(slug=slug), servings=Decimal("1"))

        m2 = Meal.objects.create(user=self.user, name="Tofu Bowl", meal_type="lunch", times_per_week=7)
        for slug in ["tofu", "sweet-potato", "fermented-cabbage", "olive-oil"]:
            MealIngredient.objects.create(meal=m2, food_item=FoodItem.objects.get(slug=slug), servings=Decimal("1"))

        m3 = Meal.objects.create(user=self.user, name="Red Lentil Dinner", meal_type="dinner", times_per_week=3)
        for slug in ["red-lentils", "potatoes", "broccoli"]:
            MealIngredient.objects.create(meal=m3, food_item=FoodItem.objects.get(slug=slug), servings=Decimal("1"))

        m4 = Meal.objects.create(user=self.user, name="Tempeh Dinner", meal_type="dinner", times_per_week=4)
        for slug in ["tempeh", "potatoes", "brussels-sprouts"]:
            MealIngredient.objects.create(meal=m4, food_item=FoodItem.objects.get(slug=slug), servings=Decimal("1"))

        m5 = Meal.objects.create(user=self.user, name="Protein Shake", meal_type="shake", times_per_week=5)
        for slug in ["rice-pea-protein-powder", "banana", "blueberries", "oat-milk", "green-kale"]:
            MealIngredient.objects.create(meal=m5, food_item=FoodItem.objects.get(slug=slug), servings=Decimal("1"))

        meals = list(Meal.objects.filter(user=self.user).prefetch_related("ingredients__food_item"))
        summary = build_weekly_nutrition_summary(meals, profile=self.user.profile)

        self.assertEqual(summary["active_meal_count"], 5)
        self.assertEqual(summary["reference_weight_kg"], 80.0)
        # Muscle Gain goal -> 1.6 g/kg * 80 kg = 128 g/day target
        self.assertEqual(summary["protein_target_g"], 128)
        self.assertGreater(summary["daily"]["protein_g"], 100)
        self.assertGreater(summary["daily"]["fiber_g"], 35)
        self.assertGreater(summary["daily"]["omega3_g"], 2.0)
        self.assertTrue(summary["amino_complete"])
        # Vitamin B12 and Vitamin D should be flagged as low without supplements/more fortification
        self.assertIn("Vitamin B12", summary["low_micro_names"])
        self.assertIn("Vitamin D", summary["low_micro_names"])


class NutritionViewsTests(TestCase):
    """Tests for Nutrition views, HTMX ingredient workflows, and dashboard integration."""

    def setUp(self):
        self.user = User.objects.create_user(
            username="meal_planner",
            password="StrongPassword123!",
        )
        self.client.force_login(self.user)

    def test_nutrition_overview_requires_login(self):
        self.client.logout()
        res = self.client.get(reverse("nutrition:overview"))
        self.assertEqual(res.status_code, 302)
        self.assertIn(reverse("login"), res.url)

    def test_create_meal_and_add_update_delete_ingredient_via_htmx(self):
        # 1. Create weekly meal
        create_res = self.client.post(
            reverse("nutrition:meal_create"),
            {
                "name": "Morning Oats",
                "meal_type": "breakfast",
                "times_per_week": 7,
                "is_active": "on",
                "notes": "Quick daily breakfast",
            },
        )
        meal = Meal.objects.get(user=self.user, name="Morning Oats")
        self.assertRedirects(create_res, reverse("nutrition:meal_edit", args=[meal.id]))

        # 2. Auto-save frequency change via HTMX
        htmx_headers = {"HTTP_HX_REQUEST": "true"}
        freq_res = self.client.post(
            reverse("nutrition:meal_edit", args=[meal.id]),
            {
                "name": meal.name,
                "meal_type": meal.meal_type,
                "times_per_week": 5,
                "is_active": "on",
                "notes": meal.notes,
            },
            **htmx_headers,
        )
        self.assertEqual(freq_res.status_code, 200)
        meal.refresh_from_db()
        self.assertEqual(meal.times_per_week, 5)

        # 3. Add ingredient via HTMX using comma decimal
        oats = FoodItem.objects.get(slug="oats")
        add_res = self.client.post(
            reverse("nutrition:ingredient_add", args=[meal.id]),
            {"food_item": oats.id, "servings": "1,5"},
            **htmx_headers,
        )
        self.assertEqual(add_res.status_code, 200)
        self.assertContains(add_res, "Rolled Oats")
        self.assertContains(add_res, "hx-swap-oob")
        ing = MealIngredient.objects.get(meal=meal, food_item=oats)
        self.assertEqual(ing.servings, Decimal("1.50"))

        # 4. Update serving via HTMX
        upd_res = self.client.post(
            reverse("nutrition:ingredient_update", args=[meal.id, ing.id]),
            {"servings": "2"},
            **htmx_headers,
        )
        self.assertEqual(upd_res.status_code, 200)
        ing.refresh_from_db()
        self.assertEqual(ing.servings, Decimal("2.00"))

        # 5. Overview & Dashboard both render meal data cleanly
        ov_res = self.client.get(reverse("nutrition:overview"))
        self.assertEqual(ov_res.status_code, 200)
        self.assertContains(ov_res, "Morning Oats")
        self.assertContains(ov_res, "5x/wk")

        dash_res = self.client.get(reverse("dashboard"))
        self.assertEqual(dash_res.status_code, 200)
        self.assertContains(dash_res, "Weekly Nutrition")
        self.assertContains(dash_res, "Morning Oats")

        # 6. Toggle active/paused
        toggle_res = self.client.post(reverse("nutrition:meal_toggle_active", args=[meal.id]))
        self.assertRedirects(toggle_res, reverse("nutrition:overview"))
        meal.refresh_from_db()
        self.assertFalse(meal.is_active)

        # 7. Delete ingredient via HTMX
        del_ing_res = self.client.post(
            reverse("nutrition:ingredient_delete", args=[meal.id, ing.id]),
            **htmx_headers,
        )
        self.assertEqual(del_ing_res.status_code, 200)
        self.assertEqual(MealIngredient.objects.filter(meal=meal).count(), 0)

        # 8. Delete meal
        del_meal_res = self.client.post(reverse("nutrition:meal_delete", args=[meal.id]))
        self.assertRedirects(del_meal_res, reverse("nutrition:overview"))
        self.assertFalse(Meal.objects.filter(id=meal.id).exists())

    def test_food_catalog_and_custom_food_creation(self):
        res = self.client.get(reverse("nutrition:food_catalog"))
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, "Food &amp; Supplement Catalog")
        self.assertContains(res, "Rolled Oats")
        self.assertContains(res, "Sunflower Seeds")
        self.assertContains(res, "Cashew Nuts")
        self.assertContains(res, "Iodized Salt")

        post_res = self.client.post(
            reverse("nutrition:food_catalog"),
            {
                "name": "Homemade Hummus",
                "category": "Legumes & Soy",
                "default_serving_g": 60,
                "default_serving_label": "3 tbsp (~60g)",
                "calories_kcal": "177",
                "protein_g": "7,9",
                "carbs_g": "14,3",
                "fat_g": "9,6",
                "fiber_g": "6,0",
                "omega3_g": "0,1",
            },
        )
        self.assertRedirects(post_res, reverse("nutrition:food_catalog"))
        custom = FoodItem.objects.get(name="Homemade Hummus")
        self.assertFalse(custom.is_core)
        self.assertEqual(custom.protein_g, Decimal("7.90"))

    def test_custom_vegan_supplements_cover_vitamin_and_omega3_gaps(self):
        # 1. Create a custom Vegan Multivitamin (values entered per 1 tablet)
        mv_res = self.client.post(
            reverse("nutrition:food_create"),
            {
                "name": "Vegan Multivitamin",
                "category": "Supplements",
                "values_per_serving": "on",
                "default_serving_label": "1 tablet",
                "vitamin_b12_mcg": "25",
                "vitamin_d_mcg": "20",
                "iodine_mcg": "150",
                "selenium_mcg": "55",
                "zinc_mg": "10",
            },
        )
        self.assertRedirects(mv_res, reverse("nutrition:food_catalog"))
        mv = FoodItem.objects.get(name="Vegan Multivitamin")
        self.assertTrue(mv.values_per_serving)
        self.assertEqual(mv.category, "Supplements")
        self.assertEqual(mv.micronutrients["vitamin_b12_mcg"], 25.0)
        self.assertEqual(mv.micronutrients["vitamin_d_mcg"], 20.0)
        self.assertEqual(mv.micronutrients["iodine_mcg"], 150.0)

        # 2. Create a custom Vegan Omega-3 Algae Capsule (per 1 capsule)
        om_res = self.client.post(
            reverse("nutrition:food_create"),
            {
                "name": "Vegan Omega-3 Algae",
                "category": "Supplements",
                "values_per_serving": "on",
                "default_serving_label": "1 capsule",
                "fat_g": "1,0",
                "omega3_g": "0,5",
            },
        )
        self.assertRedirects(om_res, reverse("nutrition:food_catalog"))
        om = FoodItem.objects.get(name="Vegan Omega-3 Algae")
        self.assertEqual(om.omega3_g, Decimal("0.500"))

        # 3. Edit the custom supplement
        edit_res = self.client.post(
            reverse("nutrition:food_edit", args=[om.id]),
            {
                "name": "Vegan Omega-3 Algae",
                "category": "Supplements",
                "values_per_serving": "on",
                "default_serving_label": "1 capsule",
                "fat_g": "1,2",
                "omega3_g": "0,6",
            },
        )
        self.assertRedirects(edit_res, reverse("nutrition:food_catalog"))
        om.refresh_from_db()
        self.assertEqual(om.omega3_g, Decimal("0.600"))

        # 4. Add both to a Daily Supplements weekly meal (7x/week) and verify calculation
        supp_meal = Meal.objects.create(
            user=self.user,
            name="Daily Supplements",
            meal_type="supplement",
            times_per_week=7,
        )
        MealIngredient.objects.create(meal=supp_meal, food_item=mv, servings=Decimal("1"))
        MealIngredient.objects.create(meal=supp_meal, food_item=om, servings=Decimal("2"))

        meals = list(Meal.objects.filter(user=self.user).prefetch_related("ingredients__food_item"))
        summary = build_weekly_nutrition_summary(meals, profile=self.user.profile)

        self.assertEqual(summary["daily"]["omega3_g"], 1.2)
        self.assertNotIn("Vitamin B12", summary["low_micro_names"])
        self.assertNotIn("Vitamin D", summary["low_micro_names"])
        self.assertNotIn("Iodine", summary["low_micro_names"])

        # 5. Delete custom supplement
        del_res = self.client.post(reverse("nutrition:food_delete", args=[om.id]))
        self.assertRedirects(del_res, reverse("nutrition:food_catalog"))
        self.assertFalse(FoodItem.objects.filter(id=om.id).exists())
