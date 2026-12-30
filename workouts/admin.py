from django.contrib import admin, messages
from django.shortcuts import redirect
from django.urls import path
from workouts.models import (
    Exercise,
    WeightEntry,
    Workout,
    WorkoutExercise,
    WorkoutLog,
    WorkoutSchedule,
)
from workouts.services import sync_core_exercises


class WorkoutExerciseInline(admin.TabularInline):
    model = WorkoutExercise
    extra = 1
    fields = ("order", "exercise", "target_sets", "target_reps", "target_weight_kg")
    ordering = ("order",)


@admin.register(Exercise)
class ExerciseAdmin(admin.ModelAdmin):
    change_list_template = "admin/workouts/exercise/change_list.html"
    list_display = ("name", "slug", "muscle_group", "secondary_groups_display", "is_core", "created_at")
    list_filter = ("muscle_group", "is_core")
    search_fields = ("name", "slug", "description")

    @admin.display(description="Secondary Groups")
    def secondary_groups_display(self, obj):
        if not obj.secondary_muscle_groups:
            return "—"
        return ", ".join(obj.secondary_muscle_groups)

    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path(
                "sync-core/",
                self.admin_site.admin_view(self.sync_core_view),
                name="workouts_exercise_sync_core",
            ),
        ]
        return custom_urls + urls

    def sync_core_view(self, request):
        if request.method == "POST":
            result = sync_core_exercises()
            self.message_user(
                request,
                f"Core exercises synced from JSON: {result['created']} created, "
                f"{result['updated']} updated ({result['total']} total).",
                level=messages.SUCCESS,
            )
        return redirect("admin:workouts_exercise_changelist")


@admin.register(Workout)
class WorkoutAdmin(admin.ModelAdmin):
    list_display = ("name", "user", "exercise_count", "total_sets", "scheduled_days", "created_at", "updated_at")
    list_filter = ("created_at", "updated_at")
    search_fields = ("name", "description", "user__username")
    inlines = [WorkoutExerciseInline]


@admin.register(WorkoutExercise)
class WorkoutExerciseAdmin(admin.ModelAdmin):
    list_display = ("workout", "exercise", "target_sets", "target_reps", "target_weight_kg", "order")
    list_filter = ("workout",)
    search_fields = ("workout__name", "exercise__name")


@admin.register(WorkoutSchedule)
class WorkoutScheduleAdmin(admin.ModelAdmin):
    list_display = ("user", "workout", "day_of_week", "recurrence", "is_active", "created_at")
    list_filter = ("day_of_week", "recurrence", "is_active")
    search_fields = ("user__username", "workout__name")


@admin.register(WorkoutLog)
class WorkoutLogAdmin(admin.ModelAdmin):
    list_display = ("workout_name", "user", "date", "status", "all_goals_completed", "well_rested", "completed_at")
    list_filter = ("status", "all_goals_completed", "well_rested", "date")
    search_fields = ("workout_name", "user__username", "notes")


@admin.register(WeightEntry)
class WeightEntryAdmin(admin.ModelAdmin):
    list_display = ("user", "weight_kg", "recorded_at", "notes", "created_at")
    list_filter = ("recorded_at", "created_at")
    search_fields = ("user__username", "notes")

