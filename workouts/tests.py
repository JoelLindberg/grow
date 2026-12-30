import datetime
import io
import json
import tempfile
from decimal import Decimal
from pathlib import Path

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import Client, RequestFactory, TestCase
from django.urls import reverse
from django.utils import timezone
from django.views.generic import TemplateView

from accounts.models import UserProfile
from config import __version__
from workouts.models import (
    Exercise,
    PlanExercise,
    WeightEntry,
    Workout,
    WorkoutExercise,
    WorkoutLog,
    WorkoutPlan,
    WorkoutSchedule,
)
from workouts.services import sync_core_exercises

User = get_user_model()


class IndexPageTests(TestCase):
    def setUp(self):
        self.factory = RequestFactory()

    def test_index_page_renders_with_autumn_theme(self):
        """Verify the index page renders with 200 status code and autumn theme content."""
        request = self.factory.get("/")
        view = TemplateView.as_view(template_name="index.html")
        response = view(request)
        response.render()

        self.assertEqual(response.status_code, 200)
        content = response.content.decode()

        self.assertIn("If you are strong, you have to be", content)
        self.assertIn("theme.css", content)
        self.assertIn("grow_theme", content)
        self.assertIn("Alpha", content)
        self.assertIn(f"v{__version__}", content)


class HomeExerciseDatabaseTests(TestCase):
    """
    Verify the initial database includes exercises focused on home workouts
    using dumbbells, bodyweight, and the ab wheel on the ground.
    """

    def test_home_exercise_variations_exist(self):
        # Push-up variations (normal, narrow, wide, decline)
        self.assertTrue(Exercise.objects.filter(name="Push-up - Normal").exists())
        self.assertTrue(Exercise.objects.filter(name="Push-up - Narrow / Diamond").exists())
        self.assertTrue(Exercise.objects.filter(name="Push-up - Wide").exists())
        self.assertTrue(Exercise.objects.filter(name="Push-up - Decline").exists())

        # Squat variations (normal, wide / sumo)
        self.assertTrue(Exercise.objects.filter(name="Squat - Normal Stance").exists())
        self.assertTrue(Exercise.objects.filter(name="Squat - Wide / Sumo Stance").exists())

        # Calf raise variations (standing, single-leg)
        self.assertTrue(Exercise.objects.filter(name="Calf Raise - Standing").exists())
        self.assertTrue(Exercise.objects.filter(name="Calf Raise - Single-Leg").exists())

        # Dumbbell raise on the floor above head for chest (Chest Pullover - Dumbbell)
        self.assertTrue(Exercise.objects.filter(name="Chest Pullover - Dumbbell").exists())

        # Ab wheel core training
        self.assertTrue(Exercise.objects.filter(name="Ab Wheel Rollout - Kneeling").exists())


class WorkoutModelTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="gym_rat", password="StrongPassword123!")
        self.pushup_normal = Exercise.objects.get_or_create(
            name="Push-up - Normal",
            defaults={"muscle_group": "Chest", "description": "Pushup"},
        )[0]
        self.pullover = Exercise.objects.get_or_create(
            name="Chest Pullover - Dumbbell",
            defaults={"muscle_group": "Chest", "description": "Floor pullover"},
        )[0]
        self.wheel = Exercise.objects.get_or_create(
            name="Ab Wheel Rollout - Kneeling",
            defaults={"muscle_group": "Core", "description": "Ab wheel"},
        )[0]

    def test_workout_creation_and_properties(self):
        workout = Workout.objects.create(
            user=self.user,
            name="Home Push & Core",
            description="Pushups and ab wheel",
        )
        self.assertEqual(str(workout), "Home Push & Core (gym_rat)")
        self.assertEqual(workout.exercise_count, 0)
        self.assertEqual(workout.total_sets, 0)
        self.assertEqual(workout.muscle_groups, [])
        self.assertEqual(workout.estimated_duration_minutes, 0)

        # Exercise 1: Bodyweight pushups (no weight set)
        we1 = WorkoutExercise.objects.create(
            workout=workout,
            exercise=self.pushup_normal,
            target_sets=4,
            target_reps=15,
            target_weight_kg=None,
            order=1,
        )
        self.assertTrue(we1.is_bodyweight)
        self.assertEqual(we1.weight_display, "Bodyweight")

        # Exercise 2: Weighted pullover
        we2 = WorkoutExercise.objects.create(
            workout=workout,
            exercise=self.pullover,
            target_sets=3,
            target_reps=10,
            target_weight_kg=Decimal("12.50"),
            order=2,
        )
        self.assertFalse(we2.is_bodyweight)
        self.assertEqual(we2.weight_display, "12.5 kg")
        self.assertIn("@ 12.5 kg", str(we2))

        self.assertEqual(workout.exercise_count, 2)
        self.assertEqual(workout.total_sets, 7)
        self.assertTrue(workout.estimated_duration_minutes > 0)

    def test_backward_compatibility_aliases(self):
        """Verify WorkoutPlan and PlanExercise aliases work seamlessly."""
        self.assertEqual(WorkoutPlan, Workout)
        self.assertEqual(PlanExercise, WorkoutExercise)

        plan = WorkoutPlan.objects.create(user=self.user, name="Alias Workout")
        pe = PlanExercise.objects.create(
            plan=plan,
            exercise=self.pushup_normal,
            target_sets=3,
            target_reps=10,
        )
        self.assertEqual(pe.workout, plan)
        self.assertEqual(plan.workout_exercises.count(), 1)
        self.assertEqual(plan.plan_exercises.count(), 1)


class WorkoutWorkflowTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username="member_one", password="StrongPassword123!")
        self.other_user = User.objects.create_user(username="member_two", password="StrongPassword123!")
        self.client.force_login(self.user)

        self.pushup_normal = Exercise.objects.get_or_create(
            name="Push-up - Normal",
            defaults={"muscle_group": "Chest", "description": "Pushup"},
        )[0]
        self.pullover = Exercise.objects.get_or_create(
            name="Chest Pullover - Dumbbell",
            defaults={"muscle_group": "Chest", "description": "Floor pullover"},
        )[0]
        self.wheel = Exercise.objects.get_or_create(
            name="Ab Wheel Rollout - Kneeling",
            defaults={"muscle_group": "Core", "description": "Wheel"},
        )[0]

    def test_unauthenticated_access_redirects_to_login(self):
        self.client.logout()
        url = reverse("workouts:workout_create")
        response = self.client.get(url)
        self.assertEqual(response.status_code, 302)
        self.assertIn("/accounts/login/", response.url)

    def test_workout_list_page_removed(self):
        response = self.client.get("/workouts/")
        self.assertEqual(response.status_code, 404)
        dash_res = self.client.get(reverse("dashboard"))
        self.assertNotContains(dash_res, "Edit Workouts")

    def test_workout_create_workflow(self):
        url = reverse("workouts:workout_create")
        post_data = {
            "name": "Home Dumbbell & Core",
            "description": "Dumbbells and wheel",
        }
        response = self.client.post(url, post_data)
        workout = Workout.objects.get(name="Home Dumbbell & Core", user=self.user)
        self.assertRedirects(response, reverse("workouts:workout_edit", kwargs={"workout_id": workout.id}))

    def test_workout_user_isolation(self):
        secret_workout = Workout.objects.create(user=self.other_user, name="Secret Workout")
        edit_url = reverse("workouts:workout_edit", kwargs={"workout_id": secret_workout.id})
        self.assertEqual(self.client.get(edit_url).status_code, 404)

        delete_url = reverse("workouts:workout_delete", kwargs={"workout_id": secret_workout.id})
        self.assertEqual(self.client.post(delete_url).status_code, 404)
        self.assertTrue(Workout.objects.filter(id=secret_workout.id).exists())

    def test_add_exercise_bodyweight_and_weighted(self):
        workout = Workout.objects.create(user=self.user, name="Push Workout")
        add_url = reverse("workouts:workout_exercise_add", kwargs={"workout_id": workout.id})

        # 1. Add bodyweight exercise (no weight specified)
        bw_data = {
            "exercise": self.pushup_normal.id,
            "target_sets": 4,
            "target_reps": 12,
            "target_weight_kg": "",
        }
        response = self.client.post(add_url, bw_data)
        self.assertRedirects(response, reverse("workouts:workout_edit", kwargs={"workout_id": workout.id}))

        we1 = WorkoutExercise.objects.get(workout=workout, exercise=self.pushup_normal)
        self.assertIsNone(we1.target_weight_kg)
        self.assertTrue(we1.is_bodyweight)
        self.assertEqual(we1.weight_display, "Bodyweight")

        # 2. Add weighted exercise with HTMX
        weighted_data = {
            "exercise": self.pullover.id,
            "target_sets": 3,
            "target_reps": 10,
            "target_weight_kg": "14.5",
        }
        htmx_response = self.client.post(add_url, weighted_data, HTTP_HX_REQUEST="true")
        self.assertEqual(htmx_response.status_code, 200)
        self.assertContains(htmx_response, "Chest Pullover - Dumbbell")
        self.assertContains(htmx_response, "14,5 kg")

        we2 = WorkoutExercise.objects.get(workout=workout, exercise=self.pullover)
        self.assertEqual(we2.target_weight_kg, Decimal("14.50"))
        self.assertFalse(we2.is_bodyweight)

        # 3. Verify newly added exercise is placed at the TOP of the list (before earlier exercises)
        ordered_exercises = list(workout.workout_exercises.order_by("order", "id"))
        self.assertEqual(ordered_exercises[0].id, we2.id)
        self.assertEqual(ordered_exercises[1].id, we1.id)

    def test_workout_editor_modal_subnav_and_schedule_days(self):
        """
        Verify Workout Editor uses the adaptive subnav + crystallized glass modal,
        includes the auto-saving Schedule Days Mon-Sun selector at the bottom,
        and Done returns to the dashboard.
        """
        workout = Workout.objects.create(user=self.user, name="Adaptive UI Workout")

        # 1. Workout Editor view includes modal, searchable combobox, Schedule Days, and Done button
        editor_res = self.client.get(reverse("workouts:workout_edit", kwargs={"workout_id": workout.id}))
        self.assertEqual(editor_res.status_code, 200)
        self.assertContains(editor_res, 'class="subnav-shell"')
        self.assertContains(editor_res, 'id="add-exercise-modal"')
        self.assertContains(editor_res, 'role="combobox"')
        self.assertContains(editor_res, 'id="available-exercises-data"')
        self.assertContains(editor_res, 'id="exercise-options-list"')
        self.assertContains(editor_res, 'class="modal-glass"')
        self.assertContains(editor_res, "Schedule Days")
        self.assertContains(editor_res, 'hx-trigger="change"')
        self.assertContains(editor_res, f'id="workout-scheduled-days-{workout.id}"')
        self.assertNotContains(editor_res, "Save Workout")
        self.assertContains(editor_res, "Done")

        # 2. Saving scheduled days via HTMX from Workout Editor returns inline confirmation + OOB scheduled label
        edit_url = reverse("workouts:workout_edit", kwargs={"workout_id": workout.id})
        htmx_save = self.client.post(
            edit_url,
            {"name": workout.name, "description": "", "days": ["1", "4"]},
            HTTP_HX_REQUEST="true",
        )
        self.assertEqual(htmx_save.status_code, 200)
        self.assertContains(htmx_save, "✓ Workout Saved (Tue, Fri)")
        self.assertContains(htmx_save, f'id="workout-scheduled-days-{workout.id}"')
        self.assertContains(htmx_save, 'hx-swap-oob="true"')
        workout.refresh_from_db()
        self.assertEqual(workout.scheduled_days, [1, 4])

    def test_edit_exercise_weight_and_prescription(self):
        workout = Workout.objects.create(user=self.user, name="Home Workout")
        we = WorkoutExercise.objects.create(
            workout=workout,
            exercise=self.pullover,
            target_sets=3,
            target_reps=10,
            target_weight_kg=Decimal("10.00"),
        )

        edit_ex_url = reverse(
            "workouts:workout_exercise_edit",
            kwargs={"workout_id": workout.id, "exercise_id": we.id},
        )

        # Update weight to 16 kg
        update_data = {
            "exercise": self.pullover.id,
            "target_sets": 4,
            "target_reps": 8,
            "target_weight_kg": "16",
        }
        post_response = self.client.post(edit_ex_url, update_data, HTTP_HX_REQUEST="true")
        self.assertEqual(post_response.status_code, 200)
        self.assertContains(post_response, "16 kg")

        we.refresh_from_db()
        self.assertEqual(we.target_weight_kg, Decimal("16.00"))
        self.assertEqual(we.target_sets, 4)

        # Update back to bodyweight by clearing weight
        bw_update_data = {
            "exercise": self.pullover.id,
            "target_sets": 4,
            "target_reps": 8,
            "target_weight_kg": "",
        }
        self.client.post(edit_ex_url, bw_update_data, HTTP_HX_REQUEST="true")
        we.refresh_from_db()
        self.assertIsNone(we.target_weight_kg)
        self.assertTrue(we.is_bodyweight)

    def test_duplicate_workout_preserves_weights(self):
        workout = Workout.objects.create(user=self.user, name="Push Workout")
        WorkoutExercise.objects.create(
            workout=workout,
            exercise=self.pushup_normal,
            target_sets=3,
            target_reps=15,
            target_weight_kg=None,
            order=1,
        )
        WorkoutExercise.objects.create(
            workout=workout,
            exercise=self.pullover,
            target_sets=3,
            target_reps=10,
            target_weight_kg=Decimal("15.00"),
            order=2,
        )

        dup_url = reverse("workouts:workout_duplicate", kwargs={"workout_id": workout.id})
        self.client.post(dup_url)

        cloned = Workout.objects.get(name="Push Workout (Copy)", user=self.user)
        self.assertEqual(cloned.exercise_count, 2)
        cloned_we2 = cloned.workout_exercises.get(exercise=self.pullover)
        self.assertEqual(cloned_we2.target_weight_kg, Decimal("15.00"))


class WorkoutScheduleTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="scheduler_user", password="StrongPassword123!")
        self.client.force_login(self.user)
        self.pushup = Exercise.objects.get_or_create(
            name="Push-up - Normal",
            defaults={"muscle_group": "Chest", "description": "Pushup"},
        )[0]
        self.squat = Exercise.objects.get_or_create(
            name="Squat - Normal Stance",
            defaults={"muscle_group": "Legs", "description": "Squat"},
        )[0]
        self.wheel = Exercise.objects.get_or_create(
            name="Ab Wheel Rollout - Kneeling",
            defaults={"muscle_group": "Core", "description": "Ab wheel"},
        )[0]

    def test_user_profile_week_start_preference(self):
        """Verify week start preference default is Monday, and can be changed to Sunday."""
        profile = self.user.profile
        self.assertEqual(profile.week_start_day, "monday")

        ordered_mon = profile.get_ordered_weekdays()
        self.assertEqual(ordered_mon[0][0], 0)
        self.assertEqual(ordered_mon[0][1], "Monday")
        self.assertEqual(ordered_mon[-1][0], 6)
        self.assertEqual(ordered_mon[-1][1], "Sunday")

        profile.week_start_day = "sunday"
        profile.save()
        ordered_sun = profile.get_ordered_weekdays()
        self.assertEqual(ordered_sun[0][0], 6)
        self.assertEqual(ordered_sun[0][1], "Sunday")
        self.assertEqual(ordered_sun[1][0], 0)
        self.assertEqual(ordered_sun[1][1], "Monday")

    def test_workout_scheduled_days_and_category_summary(self):
        """Verify Workout stores scheduled_days and computes category count & total reps."""
        workout = Workout.objects.create(
            user=self.user,
            name="Split Workout",
            scheduled_days=[0, 2, 4],  # Mon, Wed, Fri
        )
        WorkoutExercise.objects.create(
            workout=workout,
            exercise=self.pushup,
            target_sets=3,
            target_reps=12,
        )
        WorkoutExercise.objects.create(
            workout=workout,
            exercise=self.squat,
            target_sets=4,
            target_reps=10,
        )
        self.assertTrue(workout.is_scheduled_on(0))
        self.assertFalse(workout.is_scheduled_on(1))
        self.assertTrue(workout.is_scheduled_on(2))
        self.assertEqual(workout.scheduled_days_display, "Mon, Wed, Fri")
        self.assertEqual(workout.scheduled_day_indices, [0, 2, 4])
        self.assertEqual(workout.total_reps, 3 * 12 + 4 * 10)

        categories = {c["category"]: c for c in workout.category_summary}
        self.assertEqual(categories["Chest"]["count"], 1)
        self.assertEqual(categories["Chest"]["total_reps"], 36)
        self.assertEqual(categories["Legs"]["count"], 1)
        self.assertEqual(categories["Legs"]["total_reps"], 40)

    def test_save_workout_with_scheduled_days_in_editor(self):
        """Verify Workout editor saves days of the week for the entire Workout."""
        workout = Workout.objects.create(user=self.user, name="Push Workout")

        edit_url = reverse("workouts:workout_edit", kwargs={"workout_id": workout.id})
        data = {
            "name": "Push Workout",
            "description": "Chest & Triceps",
            "days": ["0", "3"],
        }
        res = self.client.post(edit_url, data)
        self.assertEqual(res.status_code, 302)

        workout.refresh_from_db()
        self.assertEqual(workout.scheduled_days, [0, 3])

    def test_schedule_week_view(self):
        """Verify weekly calendar renders with workout title, category counts, and total reps per category."""
        workout = Workout.objects.create(
            user=self.user,
            name="Upper Split",
            scheduled_days=[0],  # Monday
        )
        WorkoutExercise.objects.create(
            workout=workout,
            exercise=self.pushup,
            target_sets=3,
            target_reps=10,
        )

        schedule_url = reverse("workouts:schedule")
        res = self.client.get(schedule_url)
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, "Weekly Schedule")
        self.assertContains(res, "Upper Split")
        self.assertContains(res, "Chest:")
        self.assertContains(res, "30 reps")
        self.assertContains(res, "Add Workout")
        self.assertContains(res, "Monday")

    def test_schedule_week_start_preference_toggle_view(self):
        """Verify switching between Monday and Sunday week start via POST."""
        toggle_url = reverse("workouts:schedule_week_start")
        res = self.client.post(toggle_url, {"week_start_day": "sunday"}, HTTP_HX_REQUEST="true")
        self.assertEqual(res.status_code, 200)

        self.user.profile.refresh_from_db()
        self.assertEqual(self.user.profile.week_start_day, "sunday")

    def test_schedule_inline_add_and_remove_workouts_without_edit_day_page(self):
        """Verify Workouts can be added and removed directly on Weekly Schedule and Edit Day page is removed."""
        workout = Workout.objects.create(user=self.user, name="Monday Routine")
        second_workout = Workout.objects.create(user=self.user, name="Core Finisher")
        WorkoutExercise.objects.create(
            workout=workout,
            exercise=self.squat,
            target_sets=3,
            target_reps=12,
        )

        # Edit Day page no longer exists
        removed_res = self.client.get("/workouts/schedule/0/")
        self.assertEqual(removed_res.status_code, 404)

        # Weekly Schedule view does not contain Edit Day button, has danger Clear All + Done in action bar
        schedule_res = self.client.get(reverse("workouts:schedule"))
        self.assertEqual(schedule_res.status_code, 200)
        self.assertNotContains(schedule_res, "Edit Day")
        self.assertContains(schedule_res, "+ Add Workout")
        self.assertContains(schedule_res, "badge-danger")
        self.assertContains(schedule_res, "Clear All Workouts")
        self.assertContains(schedule_res, "Done")

        # Add workout to Monday directly from Weekly Schedule
        add_url = reverse("workouts:schedule_day_workout_add", kwargs={"day_index": 0})
        add_res = self.client.post(add_url, {"workout_id": workout.id})
        self.assertRedirects(add_res, reverse("workouts:schedule"))

        workout.refresh_from_db()
        self.assertIn(0, workout.scheduled_days)

        # Populated day still shows + Add Workout (since second_workout is available) and a remove button
        populated_res = self.client.get(reverse("workouts:schedule"))
        self.assertEqual(populated_res.status_code, 200)
        self.assertContains(populated_res, "Monday Routine")
        self.assertContains(populated_res, f'aria-label="Remove {workout.name} from Monday"')
        self.assertContains(populated_res, "Add another workout to Monday.")
        self.assertContains(populated_res, second_workout.name)

        # Remove workout from Monday via HTMX returns updated schedule overview partial
        remove_url = reverse(
            "workouts:schedule_day_workout_remove",
            kwargs={"day_index": 0, "workout_id": workout.id},
        )
        rem_res = self.client.post(remove_url, HTTP_HX_REQUEST="true")
        self.assertEqual(rem_res.status_code, 200)
        self.assertContains(rem_res, 'id="weekly-overview-container"')

        workout.refresh_from_db()
        self.assertNotIn(0, workout.scheduled_days)

    def test_schedule_clear_all_workouts(self):
        """Verify clearing all workouts from the weekly schedule."""
        workout = Workout.objects.create(
            user=self.user,
            name="Full Body",
            scheduled_days=[0, 2, 4],
        )
        clear_url = reverse("workouts:schedule_clear_all")
        res = self.client.post(clear_url)
        self.assertEqual(res.status_code, 302)

        workout.refresh_from_db()
        self.assertEqual(workout.scheduled_days, [])

    def test_assign_workout_recurring(self):
        """Verify assigning a workout at recurring intervals (daily, weekly, monthly)."""
        workout = Workout.objects.create(user=self.user, name="Leg Day")
        assign_url = reverse("workouts:schedule_workout_assign")

        # Assign Leg Day weekly on Wednesday (2)
        data = {
            "workout": workout.id,
            "day_of_week": 2,
            "recurrence": "weekly",
        }
        res = self.client.post(assign_url, data)
        self.assertEqual(res.status_code, 302)

        ws = WorkoutSchedule.objects.get(user=self.user, workout=workout)
        self.assertEqual(ws.day_of_week, 2)
        self.assertEqual(ws.recurrence, "weekly")

        # Delete recurring assignment
        del_url = reverse("workouts:schedule_assignment_delete", kwargs={"schedule_id": ws.id})
        del_res = self.client.post(del_url)
        self.assertEqual(del_res.status_code, 302)
        self.assertFalse(WorkoutSchedule.objects.filter(id=ws.id).exists())


class WorkoutExecutionAndResultTrackingTests(TestCase):
    """
    Test the User Flows Workout Steps 1-10 and PRD Workout Result Tracking:
    - View workouts scheduled for today
    - Start workout, Postpone, Skip options
    - Interactive counters and goal completion
    - Result tracking: well-rested status, notes, history
    """

    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username="gym_warrior", password="StrongPassword123!")
        self.client.force_login(self.user)

        self.pushup = Exercise.objects.get_or_create(
            name="Push-up - Normal",
            defaults={"muscle_group": "Chest", "description": "Pushup"},
        )[0]
        self.wheel = Exercise.objects.get_or_create(
            name="Ab Wheel Rollout - Kneeling",
            defaults={"muscle_group": "Core", "description": "Ab wheel"},
        )[0]

        # Create workout scheduled for today
        self.today_weekday = timezone.localdate().weekday()
        self.workout = Workout.objects.create(
            user=self.user,
            name="Daily Power Routine",
            scheduled_days=[self.today_weekday],
        )
        self.we1 = WorkoutExercise.objects.create(
            workout=self.workout,
            exercise=self.pushup,
            target_sets=3,
            target_reps=10,
            target_weight_kg=None,
        )

    def test_workout_today_view_renders_scheduled_workout(self):
        """
        Verify /workouts/today/ opens directly into the active workout with 0 / TOTAL SETS,
        localStorage persistence, and bottom Skip (red), Postpone, and Done (green) buttons,
        and /workouts/today/finish/ renders the Result Tracking — Save Workout Session page.
        """
        res = self.client.get(reverse("workouts:workout_today"))
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, "Daily Power Routine")
        self.assertNotContains(res, "Start Workout")
        self.assertNotContains(res, "Postpone for Next Day")
        self.assertNotContains(res, "Mark as Skipped")
        self.assertNotContains(res, "Save Workout Session")
        self.assertContains(res, "badge-danger")
        self.assertContains(res, "Skip")
        self.assertContains(res, "Postpone")
        self.assertContains(res, "btn-success-gym")
        self.assertContains(res, "Done")
        self.assertContains(res, reverse("workouts:workout_finish"))
        self.assertContains(res, "Push-up - Normal")
        self.assertContains(res, '"completed_sets": 0')
        self.assertContains(res, '"target_sets": 3')
        self.assertContains(res, "grow_workout_progress_")
        self.assertContains(res, "saveProgress()")

        # Result Tracking / Save Workout Session page
        finish_res = self.client.get(
            reverse("workouts:workout_finish") + f"?workout={self.workout.id}"
        )
        self.assertEqual(finish_res.status_code, 200)
        self.assertContains(finish_res, "Save Workout Session")
        self.assertContains(finish_res, 'name="completed_at"')
        self.assertContains(finish_res, "btn-success-gym")
        self.assertContains(finish_res, "Save Workout")
        self.assertContains(finish_res, "grow_workout_progress_")

    def test_dashboard_hides_completed_workouts_and_shows_all_completed_message(self):
        """
        Verify Dashboard Workouts widget:
        - Displays uncompleted workouts scheduled for today.
        - Does not display scheduled workouts that have been completed today.
        - Displays 'All workouts completed for today' when all of today's scheduled workouts are completed.
        - Displays 'No workouts scheduled for today' when no workouts are scheduled for today.
        """
        second_workout = Workout.objects.create(
            user=self.user,
            name="Evening Core Routine",
            scheduled_days=[self.today_weekday],
        )

        # 1. Both scheduled workouts are uncompleted -> both shown in Workouts widget
        res1 = self.client.get(reverse("dashboard"))
        self.assertEqual(res1.status_code, 200)
        self.assertEqual(len(res1.context["today_workouts"]), 2)
        self.assertFalse(res1.context["all_today_completed"])
        self.assertContains(res1, "Start Workout")

        # 2. Mark first workout as completed today -> only second workout remains in today_workouts
        WorkoutLog.objects.create(
            user=self.user,
            workout=self.workout,
            workout_name=self.workout.name,
            date=timezone.localdate(),
            status="completed",
            all_goals_completed=True,
        )
        res2 = self.client.get(reverse("dashboard"))
        self.assertEqual(res2.status_code, 200)
        self.assertEqual(len(res2.context["today_workouts"]), 1)
        self.assertEqual(res2.context["today_workouts"][0]["workout"].id, second_workout.id)
        self.assertFalse(res2.context["all_today_completed"])

        # 3. Mark second workout as completed today -> all_today_completed is True, shows 'All workouts completed for today'
        WorkoutLog.objects.create(
            user=self.user,
            workout=second_workout,
            workout_name=second_workout.name,
            date=timezone.localdate(),
            status="completed",
            all_goals_completed=True,
        )
        res3 = self.client.get(reverse("dashboard"))
        self.assertEqual(res3.status_code, 200)
        self.assertEqual(len(res3.context["today_workouts"]), 0)
        self.assertTrue(res3.context["all_today_completed"])
        self.assertContains(res3, "All workouts completed for today")

        # 4. If no workouts are scheduled for today at all -> shows 'No workouts scheduled for today'
        self.workout.scheduled_days = []
        self.workout.save()
        second_workout.scheduled_days = []
        second_workout.save()
        res4 = self.client.get(reverse("dashboard"))
        self.assertEqual(res4.status_code, 200)
        self.assertFalse(res4.context["all_today_completed"])
        self.assertContains(res4, "No workouts scheduled for today")

    def test_workout_postpone_action(self):
        """Verify postponing today's workout moves scheduled workout to tomorrow."""
        tomorrow_weekday = (self.today_weekday + 1) % 7
        res = self.client.post(reverse("workouts:workout_postpone"))
        self.assertEqual(res.status_code, 302)

        self.workout.refresh_from_db()
        self.assertIn(tomorrow_weekday, self.workout.scheduled_days)
        self.assertNotIn(self.today_weekday, self.workout.scheduled_days)

        log = WorkoutLog.objects.filter(user=self.user, status="postponed").first()
        self.assertIsNotNone(log)
        self.assertEqual(log.workout, self.workout)

    def test_workout_skip_action(self):
        """Verify marking today's workout as skipped logs a skipped record in WorkoutLog."""
        res = self.client.post(reverse("workouts:workout_skip"), {"notes": "Feeling sick today"})
        self.assertEqual(res.status_code, 302)

        log = WorkoutLog.objects.filter(user=self.user, status="skipped").first()
        self.assertIsNotNone(log)
        self.assertFalse(log.all_goals_completed)
        self.assertIn("Feeling sick today", log.notes)

    def test_workout_save_session_with_result_tracking(self):
        """
        Verify saving workout session creates a completed log with:
        - all_goals_completed (True or False)
        - well_rested (True or False to guide recovery)
        - notes
        - snapshot of exercises
        """
        save_url = reverse("workouts:workout_save_session")
        post_data = {
            "workout_id": self.workout.id,
            "workout_name": self.workout.name,
            "completed_at": "2026-03-10T18:30",
            "well_rested": "0",  # User reported feeling fatigued
            "all_goals_completed": "1",
            "notes": "Good pump, but muscles felt tight and tired. Need more rest.",
            "exercise_id": [self.we1.id],
            "exercise_name": [self.pushup.name],
            "exercise_sets": ["3"],
            "exercise_reps": ["10"],
            "exercise_weight": ["0"],
            "exercise_completed": [str(self.we1.id)],
        }
        res = self.client.post(save_url, post_data)
        self.assertRedirects(res, reverse("workouts:workout_history"))

        log = WorkoutLog.objects.filter(user=self.user, status="completed").first()
        self.assertIsNotNone(log)
        self.assertEqual(log.workout, self.workout)
        self.assertEqual(log.date, datetime.date(2026, 3, 10))
        self.assertEqual(log.completed_at.hour, 18)
        self.assertEqual(log.completed_at.minute, 30)
        self.assertTrue(log.all_goals_completed)
        self.assertFalse(log.well_rested)  # Correctly captured fatigued flag
        self.assertIn("Need more rest", log.notes)
        self.assertEqual(len(log.exercise_data), 1)
        self.assertTrue(log.exercise_data[0]["completed"])

    def test_workout_history_view(self):
        """Verify workout history displays logged records and rest stats."""
        WorkoutLog.objects.create(
            user=self.user,
            workout=self.workout,
            workout_name="Heavy Legs",
            status="completed",
            all_goals_completed=True,
            well_rested=False,
            notes="Tired hamstrings",
        )
        res = self.client.get(reverse("workouts:workout_history"))
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, "Heavy Legs")
        self.assertContains(res, "Fatigue Logged")
        self.assertContains(res, "All Goals Completed")
        self.assertContains(res, "Tired hamstrings")

    def test_dashboard_workouts_list_empty_and_populated_with_delete(self):
        """
        Verify dashboard Workouts card shows empty state copy with link when no workouts exist,
        and lists name, target muscle groups, total sets, Edit pen link, and Delete bin action
        when workouts exist.
        """
        empty_user = User.objects.create_user(username="fresh_user", password="StrongPassword123!")
        self.client.force_login(empty_user)
        res_empty = self.client.get(reverse("dashboard"))
        self.assertEqual(res_empty.status_code, 200)
        self.assertContains(res_empty, 'id="getting-started-banner"')
        self.assertContains(res_empty, "Get started with Workout tracking")
        self.assertContains(res_empty, "No Workouts created yet.")
        self.assertContains(res_empty, "Click here")
        self.assertContains(res_empty, "+ Add Workout")
        self.assertContains(res_empty, reverse("workouts:workout_create"))

        # Switch back to self.user who has self.workout with self.we1 (3 sets, Chest)
        self.client.force_login(self.user)
        res = self.client.get(reverse("dashboard"))
        self.assertEqual(res.status_code, 200)
        self.assertNotContains(res, 'id="getting-started-banner"')
        self.assertContains(res, self.workout.name)
        self.assertContains(res, "Chest")
        self.assertContains(res, "3 sets")
        self.assertContains(res, reverse("workouts:workout_edit", args=[self.workout.id]))
        self.assertContains(res, reverse("workouts:workout_delete", args=[self.workout.id]))

        # Delete from dashboard redirects back to dashboard
        del_res = self.client.post(
            reverse("workouts:workout_delete", args=[self.workout.id]),
            {"next": "dashboard"},
        )
        self.assertRedirects(del_res, reverse("dashboard"))
        self.assertFalse(Workout.objects.filter(id=self.workout.id).exists())


class WeightTrackingTests(TestCase):
    """
    Tests for Weight Tracking:
    - WeightEntry model & display formatting
    - Logging weight at any custom date/time
    - Editing and deleting weight entries with user isolation
    - Dashboard Weight widget (latest weight, delta, sparkline, quick log)
    - Weight Trends graph view (0, 1, multiple entries, range filters)
    """

    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username="weight_user", password="StrongPassword123!")
        self.other_user = User.objects.create_user(username="other_user", password="StrongPassword123!")
        self.client.login(username="weight_user", password="StrongPassword123!")

    def test_weight_entry_model_display_and_ordering(self):
        now = timezone.now()
        older = WeightEntry.objects.create(
            user=self.user,
            weight_kg=Decimal("76.00"),
            recorded_at=now - datetime.timedelta(days=2),
        )
        newer = WeightEntry.objects.create(
            user=self.user,
            weight_kg=Decimal("75.25"),
            recorded_at=now,
        )
        self.assertEqual(older.weight_display, "76 kg")
        self.assertEqual(newer.weight_display, "75.25 kg")

        entries = list(WeightEntry.objects.filter(user=self.user))
        self.assertEqual(entries[0].id, newer.id)
        self.assertEqual(entries[1].id, older.id)

    def test_dashboard_weight_widget_empty_and_populated(self):
        res_empty = self.client.get(reverse("dashboard"))
        self.assertEqual(res_empty.status_code, 200)
        self.assertContains(res_empty, "No weight entries yet")
        self.assertContains(res_empty, reverse("workouts:weight_trends"))

        now = timezone.now()
        WeightEntry.objects.create(
            user=self.user,
            weight_kg=Decimal("80.00"),
            recorded_at=now - datetime.timedelta(days=3),
        )
        WeightEntry.objects.create(
            user=self.user,
            weight_kg=Decimal("79.40"),
            recorded_at=now,
        )

        res = self.client.get(reverse("dashboard"))
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, "79,4 kg")
        self.assertContains(res, "-0,6 kg")
        self.assertContains(res, "dash-weight-fill")

    def test_log_weight_with_custom_timestamp_and_dashboard_redirect(self):
        custom_time = "2026-01-15T07:45"
        res = self.client.post(
            reverse("workouts:weight_add"),
            {
                "weight_kg": "74.8",
                "recorded_at": custom_time,
                "notes": "Morning fasted",
                "next": "dashboard",
            },
        )
        self.assertRedirects(res, reverse("dashboard"))

        entry = WeightEntry.objects.filter(user=self.user).first()
        self.assertIsNotNone(entry)
        self.assertEqual(entry.weight_kg, Decimal("74.80"))
        self.assertEqual(entry.recorded_at.year, 2026)
        self.assertEqual(entry.recorded_at.month, 1)
        self.assertEqual(entry.recorded_at.day, 15)
        self.assertEqual(entry.recorded_at.hour, 7)
        self.assertEqual(entry.recorded_at.minute, 45)
        self.assertEqual(entry.notes, "Morning fasted")

    def test_log_weight_invalid_values_rejected(self):
        res = self.client.post(
            reverse("workouts:weight_add"),
            {
                "weight_kg": "-5",
                "recorded_at": "2026-01-15T08:00",
            },
        )
        self.assertRedirects(res, reverse("workouts:weight_trends"))
        self.assertEqual(WeightEntry.objects.filter(user=self.user).count(), 0)

    def test_edit_and_delete_weight_entry_with_user_isolation(self):
        entry = WeightEntry.objects.create(
            user=self.user,
            weight_kg=Decimal("77.50"),
            recorded_at=timezone.now(),
            notes="Initial",
        )
        other_entry = WeightEntry.objects.create(
            user=self.other_user,
            weight_kg=Decimal("90.00"),
            recorded_at=timezone.now(),
        )

        # Edit own entry
        res_edit = self.client.post(
            reverse("workouts:weight_edit", args=[entry.id]),
            {
                "weight_kg": "76.9",
                "recorded_at": "2026-02-01T09:15",
                "notes": "Corrected",
            },
        )
        self.assertRedirects(res_edit, reverse("workouts:weight_trends"))
        entry.refresh_from_db()
        self.assertEqual(entry.weight_kg, Decimal("76.90"))
        self.assertEqual(entry.recorded_at.month, 2)
        self.assertEqual(entry.notes, "Corrected")

        # Cannot edit or delete another user's entry
        res_other_edit = self.client.post(
            reverse("workouts:weight_edit", args=[other_entry.id]),
            {"weight_kg": "88.0", "recorded_at": "2026-02-01T09:15"},
        )
        self.assertEqual(res_other_edit.status_code, 404)

        res_other_del = self.client.post(
            reverse("workouts:weight_delete", args=[other_entry.id])
        )
        self.assertEqual(res_other_del.status_code, 404)
        self.assertTrue(WeightEntry.objects.filter(id=other_entry.id).exists())

        # Delete own entry
        res_del = self.client.post(reverse("workouts:weight_delete", args=[entry.id]))
        self.assertRedirects(res_del, reverse("workouts:weight_trends"))
        self.assertFalse(WeightEntry.objects.filter(id=entry.id).exists())

    def test_weight_trends_graph_and_range_filtering(self):
        # Empty state
        res_empty = self.client.get(reverse("workouts:weight_trends"))
        self.assertEqual(res_empty.status_code, 200)
        self.assertContains(res_empty, "No weight entries yet")

        now = timezone.now()
        # Single entry state
        WeightEntry.objects.create(
            user=self.user,
            weight_kg=Decimal("78.00"),
            recorded_at=now - datetime.timedelta(days=40),
        )
        res_single = self.client.get(reverse("workouts:weight_trends"))
        self.assertEqual(res_single.status_code, 200)
        self.assertContains(res_single, "Log one more entry to draw your trend line.")

        # Multiple entries across ranges
        WeightEntry.objects.create(
            user=self.user,
            weight_kg=Decimal("77.20"),
            recorded_at=now - datetime.timedelta(days=10),
        )
        WeightEntry.objects.create(
            user=self.user,
            weight_kg=Decimal("76.50"),
            recorded_at=now - datetime.timedelta(days=2),
        )

        # All range: 3 entries, net change -1,5 kg (European comma default)
        res_all = self.client.get(reverse("workouts:weight_trends") + "?range=all")
        self.assertEqual(res_all.status_code, 200)
        self.assertContains(res_all, "76,5 kg")
        self.assertContains(res_all, "-1,5 kg")
        self.assertContains(res_all, "3 entries")
        self.assertContains(res_all, "<polyline")

        # 7d range: only the entry from 2 days ago
        res_7d = self.client.get(reverse("workouts:weight_trends") + "?range=7d")
        self.assertEqual(res_7d.status_code, 200)
        self.assertContains(res_7d, "1 entry")

        # 30d range: 2 entries (10 days ago and 2 days ago), change -0,7 kg
        res_30d = self.client.get(reverse("workouts:weight_trends") + "?range=30d")
        self.assertEqual(res_30d.status_code, 200)
        self.assertContains(res_30d, "2 entries")
        self.assertContains(res_30d, "-0,7 kg")

        # Switching profile preference to dot displays dot-formatted weights
        self.user.profile.decimal_separator = "."
        self.user.profile.save()
        res_dot = self.client.get(reverse("workouts:weight_trends") + "?range=all")
        self.assertEqual(res_dot.status_code, 200)
        self.assertContains(res_dot, "76.5 kg")
        self.assertContains(res_dot, "-1.5 kg")

    def test_comma_and_dot_decimal_inputs_for_body_and_exercise_weights(self):
        """Verify both comma (European) and dot decimal inputs work for body weight and exercise weight."""
        # 1. Body weight entry with comma
        res_add = self.client.post(
            reverse("workouts:weight_add"),
            {
                "weight_kg": "74,25",
                "recorded_at": "2026-04-01T08:00",
                "notes": "Comma input",
            },
        )
        self.assertRedirects(res_add, reverse("workouts:weight_trends"))
        entry = WeightEntry.objects.filter(user=self.user, notes="Comma input").first()
        self.assertIsNotNone(entry)
        self.assertEqual(entry.weight_kg, Decimal("74.25"))

        # 2. Exercise target weight with comma
        workout = Workout.objects.create(user=self.user, name="Comma Test Workout")
        ex = Exercise.objects.first()
        ex_res = self.client.post(
            reverse("workouts:workout_exercise_add", kwargs={"workout_id": workout.id}),
            {
                "exercise": ex.id,
                "target_sets": 3,
                "target_reps": 10,
                "target_weight_kg": "12,5",
            },
            HTTP_HX_REQUEST="true",
        )
        self.assertEqual(ex_res.status_code, 200)
        self.assertContains(ex_res, "12,5 kg")
        we = WorkoutExercise.objects.get(workout=workout, exercise=ex)
        self.assertEqual(we.target_weight_kg, Decimal("12.50"))

        # 3. Workout session save with comma weight
        save_res = self.client.post(
            reverse("workouts:workout_save_session"),
            {
                "workout_id": workout.id,
                "workout_name": workout.name,
                "well_rested": "1",
                "exercise_id": [str(we.id)],
                "exercise_name": [ex.name],
                "exercise_sets": ["3"],
                "exercise_reps": ["10"],
                "exercise_weight": ["12,5"],
                "exercise_completed": [str(we.id)],
            },
        )
        self.assertRedirects(save_res, reverse("workouts:workout_history"))
        log = WorkoutLog.objects.filter(user=self.user, workout=workout).first()
        self.assertEqual(log.exercise_data[0]["weight"], 12.5)


class CoreExerciseSyncTests(TestCase):
    """
    Tests for repo-managed core exercises:
    - Stable `slug`, `is_core`, and `secondary_muscle_groups`
    - Renaming a core exercise by `slug` updates the existing row without creating duplicates
    - Custom user exercises (`is_core=False`) remain untouched
    - `sync_exercises` management command and Django Admin sync trigger
    """

    def test_seeded_core_exercises_have_slug_is_core_and_secondary_groups(self):
        pushup = Exercise.objects.get(slug="push-up-normal")
        self.assertEqual(pushup.name, "Push-up - Normal")
        self.assertTrue(pushup.is_core)
        self.assertEqual(pushup.muscle_group, "Chest")
        self.assertIn("Arms", pushup.secondary_muscle_groups)
        self.assertIn("Core", pushup.secondary_muscle_groups)
        self.assertEqual(pushup.all_muscle_groups, ["Chest", "Arms", "Core"])

        # Newly added exercises exist
        self.assertTrue(Exercise.objects.filter(slug="rdl-barbell", is_core=True).exists())
        self.assertTrue(Exercise.objects.filter(slug="spider-crawl-floor", is_core=True).exists())
        self.assertTrue(Exercise.objects.filter(slug="bear-crawl", is_core=True).exists())

    def test_sync_renames_by_slug_without_duplicating_and_preserves_custom_exercises(self):
        pushup = Exercise.objects.get(slug="push-up-normal")
        original_id = pushup.id

        # Create a custom user exercise
        custom = Exercise.objects.create(
            name="My Custom Band Pull",
            muscle_group="Back",
            is_core=False,
            description="User-defined custom exercise.",
        )

        # Simulate renaming Push-up - Normal in a JSON seed file while keeping the same slug
        custom_json_data = [
            {
                "slug": "push-up-normal",
                "name": "Push-up - Standard Floor",
                "muscle_group": "Chest",
                "secondary_muscle_groups": ["Arms", "Core", "Shoulders"],
                "description": "Updated description.",
            }
        ]
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False, encoding="utf-8") as tmp:
            json.dump(custom_json_data, tmp)
            tmp_path = Path(tmp.name)

        try:
            result = sync_core_exercises(json_path=tmp_path)
            self.assertEqual(result["created"], 0)
            self.assertEqual(result["updated"], 1)

            pushup.refresh_from_db()
            self.assertEqual(pushup.id, original_id)
            self.assertEqual(pushup.name, "Push-up - Standard Floor")
            self.assertIn("Shoulders", pushup.secondary_muscle_groups)
            self.assertEqual(Exercise.objects.filter(slug="push-up-normal").count(), 1)

            # Custom exercise untouched
            custom.refresh_from_db()
            self.assertFalse(custom.is_core)
            self.assertEqual(custom.name, "My Custom Band Pull")
        finally:
            tmp_path.unlink(missing_ok=True)

    def test_sync_exercises_management_command_and_admin_trigger(self):
        out = io.StringIO()
        call_command("sync_exercises", stdout=out)
        output = out.getvalue()
        self.assertIn("Core exercises synced:", output)
        self.assertIn("0 created", output)

        # Django Admin sync trigger (staff superuser)
        admin_user = User.objects.create_superuser(
            username="admin_sync",
            email="admin@example.com",
            password="StrongPassword123!",
        )
        client = Client()
        client.force_login(admin_user)
        sync_url = reverse("admin:workouts_exercise_sync_core")
        res = client.post(sync_url)
        self.assertRedirects(res, reverse("admin:workouts_exercise_changelist"))
