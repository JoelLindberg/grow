# Changelog

All notable changes to GROW will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to a simple Major.Minor versioning scheme.

---

## [0.1-alpha] - 2026-12-30

### Highlights
- First alpha release of GROW for planning home workouts, tracking sessions, monitoring body weight trends, and customizing regional preferences.

### Added
- **Dashboard & Onboarding**:
  - **Weekly Schedule** sits at the top of the dashboard with today's scheduled workout, quick **Start Workout** / **Postpone** / **Skip** actions, and a compact overview of your week.
  - **Workouts** list right on the dashboard showing each workout's name, target muscle groups, total sets, and quick Edit/Delete buttons, plus a **+ Add Workout** button.
  - Helpful getting-started banner for new users explaining how to create and schedule their first workout.
- **Workouts & Exercise Library**:
  - Built-in library of home exercises (bodyweight, dumbbells, ab wheel) with both primary and secondary muscle groups.
  - Create and edit workouts with a searchable exercise picker that filters by name or muscle group (including secondary muscles).
  - Auto-saving **Schedule Days** (Mon–Sun) right inside **Edit Workout**—no extra save button needed.
  - Admins can update the built-in exercise library without creating duplicates or touching custom user exercises.
- **Active Workout Session & History**:
  - Pressing **Start Workout** launches straight into your active session with `+`/`-` counters for sets, reps, and weight—progress is saved locally so you don't lose it if you close the app.
  - Bottom action bar with **Skip**, **Postpone**, and **Done** buttons.
  - Dedicated **Save Workout Session** screen where you can review your session, adjust the date & time, note how rested you felt, add reflections, and save to **Workout History**.
- **Weekly Schedule**:
  - Manage the entire week from a single page—add or remove workouts directly on any day card (empty or populated) with a trash-can button and **+ Add Workout** bar.
  - Quick **Clear All Workouts** warning button on the left and a **Done** button on the right.
- **Weight Tracking**:
  - Dashboard **Weight** card showing your latest weight, change since the previous entry, mini trend line, and quick **+ Log Weight** button.
  - **Weight Trends** graph page with time range filters (`7D`, `30D`, `90D`, `1Y`, `All`), summary stats (Current, Change, Low, High), interactive graph points, and full edit/delete history with editable date & time.
- **Profile & Regional Settings**:
  - Choose your **Start of the Week** (Monday–Sunday default or Sunday–Saturday) and **Decimal Separator** (comma `,` default or dot `.`) to suit European and US preferences.
  - Both comma (`75,5`) and dot (`75.5`) are accepted everywhere you enter body weight or exercise weights.
- **Accounts & Theme**:
  - Sign in, sign out, and switch between Light and Dark mode using a clean icon-only toggle.
  - Instant menu opening and consistent **Done** buttons on edit pages for snappier mobile use.

### Upgrade Notes
- Apply database migrations (`python manage.py migrate`) after updating so new tables and fields (weight tracking, regional profile settings, and exercise catalog updates) are created.
- Core exercises can be synced anytime with `python manage.py sync_exercises` or from the **Sync Core Exercises** button in the admin panel.

