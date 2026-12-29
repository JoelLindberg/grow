# Changelog

All notable changes to GROW will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to a simple Major.Minor versioning scheme.

---

## [0.1-alpha] - 2026-11-01

### Highlights
- Initial alpha deployment ready for early testing on MariaDB 11.4 with Phusion Passenger.

### Added
- **Authentication & Profiles**: Account registration, login, logout, and profile management (`accounts`).
- **Workout Logging & Scheduling**:
  - `Workout`, `WorkoutExercise`, `WorkoutSchedule`, and `WorkoutLog` models.
  - Streamlined dashboard with **Weekly Schedule** (today's workout + Start Workout) at the top, inline **Workouts** list, and a getting-started banner for new users.
  - **Edit Workout** view with auto-saving Mon–Sun **Schedule Days** and a free-text searchable exercise picker (filters by name, primary, and secondary muscle groups).
  - Active workout session at `/workouts/today/` (Skip/Postpone/Done bar) leading to the **Save Workout Session** page (`/workouts/today/finish/`) with editable date & time.
  - Inline **Weekly Schedule** management (add/remove directly on each day card) and workout history at `/workouts/history/`.
- **Weight Tracking**:
  - `WeightEntry` model with editable measurement timestamps (`recorded_at`).
  - Dashboard **Weight** widget with latest value, delta, sparkline, and quick-log modal.
  - **Weight Trends** graph page (`/workouts/weight/`) with range filters (`7D`, `30D`, `90D`, `1Y`, `All`) and entry edit/delete.
- **Core Exercise Catalog & Sync**:
  - Repo-managed exercises in `workouts/data/core_exercises.json` with stable `slug`, `is_core`, and `secondary_muscle_groups`.
  - Idempotent sync via `python manage.py sync_exercises` or the **Sync Core Exercises** button in Django Admin.
- **Profile Settings & Regional Formats**:
  - Added `/accounts/profile/` with **Start of the Week** (`Monday – Sunday` default / `Sunday – Saturday`) and **Decimal Separator** (`,` default / `.`) for European and US users.
  - All body weight and exercise weight inputs accept both `,` and `.` regardless of locale or display setting.
- **UI & Polish**:
  - Icon-only Light/Dark theme toggle and instant menu reveals (removed sluggish `backdrop-filter` transitions).
- **Environment & Deployment**:
  - Production security defaults (fail-closed `DEBUG=False` and secret key validation).
  - Configurable `STATIC_ROOT`, `CSRF_TRUSTED_ORIGINS`, and `ENV_FILE`.
  - Local MariaDB 11.4 container with `docker-compose.yml`.

