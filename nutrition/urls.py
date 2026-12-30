from django.urls import path

from nutrition import views

app_name = "nutrition"

urlpatterns = [
    path("", views.nutrition_overview, name="overview"),
    path("meals/new/", views.meal_create, name="meal_create"),
    path("meals/<int:meal_id>/edit/", views.meal_edit, name="meal_edit"),
    path("meals/<int:meal_id>/delete/", views.meal_delete, name="meal_delete"),
    path("meals/<int:meal_id>/toggle/", views.meal_toggle_active, name="meal_toggle_active"),
    path("meals/<int:meal_id>/ingredients/add/", views.ingredient_add, name="ingredient_add"),
    path(
        "meals/<int:meal_id>/ingredients/<int:ingredient_id>/update/",
        views.ingredient_update,
        name="ingredient_update",
    ),
    path(
        "meals/<int:meal_id>/ingredients/<int:ingredient_id>/delete/",
        views.ingredient_delete,
        name="ingredient_delete",
    ),
    path("foods/", views.food_catalog, name="food_catalog"),
    path("foods/new/", views.food_create, name="food_create"),
    path("foods/<int:food_id>/edit/", views.food_edit, name="food_edit"),
    path("foods/<int:food_id>/delete/", views.food_delete, name="food_delete"),
]
