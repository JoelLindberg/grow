# UX workflows

> **Core Scope — Weekly Planning Only**: GROW focuses strictly on planning on a **Weekly basis** across both Workouts and Nutrition. Users manage simple weekly routines and meal estimates while setting long-term goals on their profile so data stays focused and ready for future AI coaching feedback.

## Dashboard

1. Login
2. If no `Workouts` exist yet, a getting-started info banner appears at the very top explaining that you need to create a Workout and schedule it to start tracking, with a **+ Add Workout** button.
3. You will see a dashboard with widgets (ordered for quick workout access):
    - **Weekly Schedule** (top widget — first thing seen after login)
      - Today's scheduled workout(s):
        - A "Start Workout" button is displayed next to each scheduled workout
        - Quick actions to "Postpone" or "Skip" today's workout
        - If there are no workouts scheduled for today, displays "No workouts scheduled for today"
        - If all `Workouts` have been marked as completed for the given day, displays "All workouts completed for today"
      - Compact weekly overview underneath:
        - Shows the days that have scheduled `Workouts` and the `Workouts` count per day
      - **Edit Schedule** link/button
        - Takes you to the **Weekly Schedule** view where you can add, remove, and clear all workouts directly on each day card
    - **Workouts**
      - Lists saved workouts directly on the dashboard with:
        - Name, Target muscle groups, total Sets
        - Edit button (pen icon) opening the **Edit Workout** view
        - Delete button (bin icon) to delete the workout directly from the dashboard
      - A **+ Add Workout** button below the list triggers the Create Workout flow
      - When no workouts exist, displays: *"No Workouts created yet. Click here to add a workout or click the '+ Add Workout' button below."*
    - **Workout History**
      - How many workouts have been completed and what the completion rate is (percentage)
    - **Weight**
      - Displays the latest logged body weight, change since the previous entry, and a compact trend sparkline
      - **+ Log Weight** opens a modal to record weight at any custom date/time
      - **Weight Graph** / **View Graph** opens the full Weight Trends graph page
    - **Weekly Nutrition (Meals)**
      - Shows a quick summary of your weekly meal plan: estimated daily average protein, carbs, fiber, calories, amino acid completeness status, and any potential nutrient gaps to watch
      - Lists active weekly meals with their weekly frequency (e.g., `7x/wk`, `3x/wk`, `5x/wk`)
      - Quick actions to **Edit Meals** / open **Weekly Nutrition** or **+ Add Meal**
3. You can also navigate between **Today**, **Schedule**, **Nutrition**, **History**, **Weight**, and **Profile** using the navigation menu.


## Today's Workout
Intended usage workflow for performing a Workout:

1. Login
2. You will see the Dashboard with the **Weekly Schedule** widget at the top
3. The top section of **Weekly Schedule** shows the `Workouts` scheduled for today
    - Scheduled `Workouts` that have been marked as completed are hidden
4. Click **Start Workout** to enter the active **Workout Perform** view immediately (no extra "Start Workout" button inside the session)
5. Next to each exercise in the list there are pre-filled counters:
    - Sets display `0 / TOTAL SETS` set in the `Workout` for the given exercise (`+` / `-` buttons).
    - Reps display the reps for the current set (`+` / `-` buttons).
    - Weights display the weight for the current set (`+` / `-` buttons).
    - A checkbox marks each exercise as completed.
    - All adjustments and completion states are persisted to `localStorage` so progress is not lost if the app or page closes.
6. The bottom action bar provides three session actions:
    - **Skip** (red): marks today's workout as skipped.
    - **Postpone** (default): moves today's workout to tomorrow.
    - **Done** (green): ends the active workout session without saving to the database yet, and navigates to the **Result Tracking — Save Workout Session** page.
7. On the **Save Workout Session** page, review your recorded sets/reps/weights, set or adjust the **Date & Time**, answer the energy/recovery and goals questions, add optional notes, and click the green **Save Workout** button to record the session permanently in workout history.


## Edit Workout (Create, Edit & Schedule a Workout)

There is no separate **Edit Workouts** overview page—workouts are managed directly from the dashboard's **Workouts** widget:

1. Login
2. On the Dashboard **Workouts** widget, click **+ Add Workout** to create a new `Workout`, or click the **Edit (pen icon)** next to an existing `Workout` to open **Edit Workout**
3. Edit the `Workout`:
    * Add exercises
        1. Click the **+ Add Exercise** button
        2. A crystallized glass modal opens with a **searchable exercise dropdown** (type free text to filter by exercise name or muscle group, e.g., `"squat"` or `"legs"`)
          * Select a matching exercise from the filtered list
          * Set the number of sets
          * Set the number of reps per set
          * Set the weight (optional; blank or `0` is bodyweight)
          * Click **+ Add Exercise**
            - Closes the modal and automatically saves the `Workout`
          * Newly added exercises appear at the top of the exercise list
    * Remove exercises
        * Click remove exercise (bin icon)
    * Edit exercises
        * Click edit exercise (pen icon)
        * Change sets, reps, or weight and click **Save Exercise**
    * Schedule Days (top of **Edit Workout**)
        * Toggle any Mon–Sun buttons to schedule the workout on those days of the week
        * Changes **auto-save immediately on click** via HTMX (no separate Save button needed)
4. When done editing, click **Done** (right side of the bottom/top action bar) or the `< Today` breadcrumb to return to the Dashboard.


## Weekly Schedule

1. Login
2. Navigate to **Weekly Schedule** via the **Edit Schedule** link/button on the Dashboard or the navigation menu.
3. You will see a vertical mobile-first overview of your `Workouts` for the week (with a Monday/Sunday week-start toggle):
    - Each day card shows the scheduled `Workout` titles, exercise/rep totals, and category counts (e.g., Legs, Arms, Chest) with total reps per category.
    - Each scheduled workout has a **trash can** remove button next to it to remove it from that day immediately in place (no separate **Edit Day** page).
    - Every day card (both empty and populated days) includes a bottom **+ Add Workout** bar to select and add a workout directly on that day.
    - Adding and removing workouts updates the schedule immediately in place via HTMX.
4. Bottom/top action bar:
    - **Clear All Workouts** (left, styled red as a warning) removes all scheduled workouts across the week after confirmation.
    - **Done** (right) returns one step back to the Dashboard.


## Weight Tracking

1. Login
2. Use the **Weight** widget on the Dashboard to see your latest weight, change from the previous entry, and a mini trend sparkline.
3. Click **+ Log Weight** (on either the Dashboard widget or the **Weight Trends** page) to enter a weight in `kg`, adjust the date and time (`datetime-local`), and add an optional note.
4. Open **Weight Graph** / **Weight** in the navigation menu to view the **Weight Trends** graph page:
    - Filter the trend graph by time range (`7D`, `30D`, `90D`, `1Y`, `All`).
    - View summary metrics (Current, Change, Low, High).
    - Tap or hover over graph points to inspect exact values, timestamps, and notes.
    - Edit or delete recorded entries from the history list below the graph.


## Weekly Nutrition Planning

GROW's nutrition planning is intentionally relaxed and non-micromanaged—focused on rough weekly estimates rather than weighing every gram or scheduling exact meal times:

1. Login and open **Nutrition** (`/nutrition/`) from the navigation menu or the Dashboard **Weekly Nutrition** widget.
2. View your **Weekly Estimate Summary**:
    - Estimated **Daily Averages** (Calories, Protein vs. rough goal target, Carbs, Fat, Fiber, Omega-3).
    - **Potential Gaps** summary highlighting any essential amino acids, vitamins, or minerals estimated below daily reference levels.
    - Instant-switch breakdown tabs for **Amino Acids** (all 9 essential amino acids), **Vitamins & Minerals**, and **Fats & Fiber**.
3. Manage your **Weekly Meals**:
    - Click **+ Add Meal** to create a recurring meal (e.g., `Breakfast`, `Lunch`, `Dinner`, `Snack`, `Shake / Drink`) and choose how many times per week you roughly eat it (`1x`–`7x / week`, where `7x` = Daily).
    - Inside **Edit Meal**, toggle `1x`–`7x / week` (auto-saves immediately via HTMX) and tap **+ Add Ingredient** to search the built-in plant-based food catalog (filtering by food name or category) and pick a rough portion multiplier (e.g., `1x` typical serving such as `1 bowl (~80g)`, `0.5x`, `1.5x`, `2x`).
    - Toggle a meal active/inactive to test changes to your weekly estimate without deleting it.
4. Browse or extend the **Food Catalog** (`/nutrition/foods/`):
    - Inspect per-100g and typical serving nutrition for core foods, or add custom foods (`is_core=False`) for personal brands/staples.


## Profile Settings (Measurements, Long-Term Goals & Regional Formats)

1. Open **Profile** / **Profile Settings** (`/accounts/profile/`) from the navigation menu.
2. Configure **Body Measurements & Long-Term Goals**:
    - **Height** (`cm`) for body measurement and nutrition context.
    - **Target Weight** (`kg`) as a long-term weight goal.
    - **Long-Term Goals** (multi-choice checkboxes): select one or more of **Muscle Gain**, **Cardio**, and **Weight Loss**.
3. Configure regional preferences (defaults are European):
    - **Start of the Week**: `Monday – Sunday` (European default) or `Sunday – Saturday` (US).
    - **Decimal Separator**: Comma `,` (European default, e.g. `75,5 kg`) or dot `.` (US/International, e.g. `75.5 kg`) for displaying weights and measurements across the app.
4. Both `,` and `.` are always accepted when entering weights, height, or serving portions regardless of the selected display preference.


## User Invitation & Onboarding (Invite-Only)
Intended workflow for inviting a new member:

1. **Admin generates invitation**:
   * Admin navigates to the Admin Panel / Invitation Manager.
   * Admin enters the recipient's email address and clicks "Send Invitation".
   * System generates a secure, cryptographically random single-use token with a finite lifespan (e.g., 72 hours).
   * System sends an email with the link: `https://grow.app/register/<token>/`.
2. **Invitee registers**:
   * Invitee clicks the link in their email.
   * System validates:
     - Does the token exist in the database?
     - Has the token already been used?
     - Has the token expired (exceeded TTL)?
   * If valid:
     - Invitee is presented with the Registration form (email is pre-filled and locked).
     - Invitee chooses a username and strong password.
     - Upon submission, user account is created, the invite token is marked as accepted/invalidated, and the user is logged in.
   * If invalid/expired:
     - Invitee is presented with a clear message explaining that the invite link is invalid or expired, with instructions to request a fresh invite from the admin.