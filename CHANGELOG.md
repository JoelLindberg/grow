# Changelog

All notable changes to GROW will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to a simple Major.Minor versioning scheme.

---

## [0.2-alpha] - 2026-12-30

### Highlights
- Relaxed weekly plant-based meal planning with nutritional gap detection (amino acids, vitamins, minerals, fats/omega-3, fiber, and macros).
- Personal body measurements and long-term goal settings on the user profile.
- Established **weekly-only planning** as the core scope across the entire GROW app.

### Added
- **Weekly Nutrition Planning (`/nutrition/`)**:
  - Create and edit recurring weekly meals (`Breakfast`, `Lunch`, `Dinner`, `Snack`, `Shake / Drink`, `Supplements`, `Other`) with an auto-saving **Times per Week** (`1x`–`7x / week`) selector.
  - Add rough ingredients via a searchable food combobox with typical serving sizes and inline `+`/`-` serving adjusters—no strict daily gram or time-of-day micro-logging.
  - Pause/enable individual meals to experiment with your weekly estimate without deleting them.
  - **Daily Average Estimate & Coverage Check**: aggregates active weekly meals (`weekly total ÷ 7`) to show daily calories, protein (against a rough weight- and goal-based target), carbs, fat, fiber, and omega-3, plus a **Potential Gaps** callout for nutrients below 75% of daily reference values.
  - Instant-switch nutrient breakdown tabs for **All 9 Essential Amino Acids** (WHO/FAO adult reference), **Key Vitamins & Minerals** (14 plant-based essentials including B12, Vitamin D, Iron, Calcium, Zinc, Iodine, Selenium, Folate, Magnesium, Potassium), and **Fats & Fiber**.
- **Plant-Based Food & Supplement Catalog (`/nutrition/foods/`)**:
  - Repo-managed core food catalog (`nutrition/data/core_foods.json`) pre-seeded with **41 plant-based staples** (including rolled oats, berries, pumpkin/chia/sunflower/flax/hemp seeds, cashews/walnuts/almonds, tofu, tempeh, red lentils, potatoes, sweet potatoes, fermented cabbage, broccoli, Brussels sprouts, green kale, fortified oat/soy milk, nutritional yeast, and Swedish-standard iodized salt).
  - Dedicated **Supplements** category with per-serving (`1 tablet / capsule`) entry mode alongside per-100g whole foods, letting users enter exact label values for Omega-3, fats, and all 14 tracked vitamins and minerals.
  - Create, edit, and delete custom foods and supplements (`is_core=False`) without being overwritten when core foods are synced.
  - Sync core foods anytime via `python manage.py sync_foods` or the **Sync Core Foods** button in Django Admin.
- **Dashboard & Navigation Integration**:
  - Replaced the placeholder Meals card on the Dashboard with a live **Weekly Nutrition** widget showing daily average macros, amino acid completeness status, active meals, and top nutrients to watch.
  - Added **Nutrition** / **Weekly Nutrition** links to both desktop and mobile navigation menus.
- **Profile: Body Measurements & Long-Term Goals (`/accounts/profile/`)**:
  - Added **Height (cm)**, **Long-Term Goal Weight (kg)**, and multi-choice **Long-Term Focus** goals (**Muscle Gain**, **Cardio**, **Weight Loss**), accepting both comma (`,`) and dot (`.`) decimal separators.
  - Profile goals and body weight automatically inform daily protein and essential amino acid reference targets in Weekly Nutrition.

### Changed
- **Weekly-Only Planning Scope**: Updated `docs/PRD.md`, `ARCHITECTURE.md`, `docs/user-flows.md`, `AGENTS.md`, and `README.md` to establish weekly-basis planning across both Workouts and Nutrition as a core product constraint feeding long-term goal tracking and future AI feedback.

### Upgrade Notes
- Apply database migrations (`python manage.py migrate`) after updating so the new profile measurement/goal fields, nutrition tables, and all 41 core plant-based foods are created and seeded automatically.
- Core foods can be re-synced anytime with `python manage.py sync_foods` or from the **Sync Core Foods** button in Django Admin (`/admin/nutrition/fooditem/`).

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

