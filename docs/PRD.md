# Product Requirements Document - GROW

## Vision
*If you are strong, you have to be kind.*  
*A strong body and mind to be kind.*
*Strong Body - Strong Mind*

**The stronger you get, the kinder you become**

"Cultivating a strong body and mind creates the foundation necessary to be kind. When you are physically resilient and mentally balanced, you manage stress better, allowing you to extend genuine empathy and compassion to others without depleting your own energy."

## Core Product Constraint: Weekly Planning Only
GROW intentionally scopes all planning—both **Workouts** and **Nutrition**—to a **Weekly basis only**.
* Users focus their efforts in manageable, repeatable weekly chunks rather than complex multi-month calendars or tedious daily micro-logging.
* Weekly workout schedules, weekly meal estimates, body weight logs, and the user's **Long-Term Goals** provide clean, structured input data so a future AI assistant can evaluate whether the user is on track toward their long-term goals and suggest practical adjustments.

## MVP Features

### 1. Workout Planning

* Focuses on **classic bodybuilding exercises**, starting primarily with exercises that can be performed at home using **dumbbells, bodyweight, and resistance bands** (plus floor core tools like the ab wheel).
* Defines the structure of a `Workout`
    - Exercise
        - Sets
        - Reps
        - Weight (kg, optional — defaults to bodyweight)
    - A `Workout` is defined by a name and the exercises that make up the `Workout`.
    - There can be as many `Workouts` as the user wants.
    - `Workouts` can be created, edited, and deleted by the user.
* `Schedule` **Prioritized feature**
    - Implements `Workouts` according to user selection on a **Weekly basis**.
    - The user sees an overview of one week of the schedule.
    - The overview is based on a vertical workflow in order to fit the mobile-first approach.
    - The user can change the preferred start of the week (e.g. Monday - Sunday or Sunday - Saturday). This is done in the user profile settings. Use Monday as the default.
* Workout result tracking **Prioritized feature**
    - Tracks results of workouts
        - If all goals were completed or not
        - Well rested or not. This can help guiding the user to implement more rest days.
        - Any notes the user wants to add
* Plant-based Weekly Nutrition Planning (Relaxed Estimation)
    - Not intended for exact daily food logging or strict gram/time-of-day micromanagement.
    - Users define recurring weekly meals (e.g. Breakfast, Lunch, Dinner, Snack, Protein Shake), pick rough ingredients/servings, and specify **how many times per week** (`1x`–`7x`) they roughly eat each meal.
    - Calculates rough **daily average** and **weekly total** nutritional estimates across the week to surface potential gaps:
        - Macros & energy: calories, protein, carbs, total & saturated fat, fiber, and omega-3/omega-6 fats
        - Essential amino acids (all 9 EAAs) to check whether combined plant-based meals provide a complete amino acid profile
        - Key vitamins and minerals important on a plant-based diet (e.g. Vitamin B12, Vitamin D, Iron, Calcium, Zinc, Iodine, Selenium, Magnesium, Potassium, Folate, Vitamins A/C/E/K)
    - Powered by a repo-managed core food catalog (`core_foods.json`) synced into the database (`sync_foods`), while allowing users to add custom foods without overwriting them.
* Weight Tracking
    - Allow the user to enter his/her weight at any point of time. Time can be altered by the user when entering the weight.
    - A graph view page should be available showing the weight trends.
* Profile, Body Measurements & Long-Term Goals
    - Body measurements & long-term goals stored on the user's profile (`/accounts/profile/`):
        - **Height** (`cm`) for measurement and nutritional context.
        - **Target Weight** (`kg`) as a long-term weight goal.
        - **Long-Term Goals** (multi-choice): **Muscle Gain**, **Cardio**, **Weight Loss**.
    - Regional preferences supporting both US and European conventions, with **European defaults**:
        - **Start of week**: Monday–Sunday (European default) or Sunday–Saturday (US).
        - **Decimal separator**: Comma (`,`, European default) or dot (`.`, US/International) for numeric display. Both `,` and `.` must always be accepted on input.

### 2. User Access & Authentication (Invite-Only)
* **No Open Self-Service Registration**: To prevent platform abuse and eliminate spam management overhead, public registration is disabled initially.
* **Admin-Managed Invitations**:
    - Admins generate invitations from the admin panel by entering the invitee's email address.
    - An invitation email is sent containing a secure, unguessable registration link.
* **Token Protection & Expiration**:
    - High-entropy cryptographic token in the URL (`/register/<token>/`) to prevent brute-force guessing.
    - Time-limited validity (e.g., expires after 48–72 hours).
    - Single-use policy: token is invalidated immediately upon successful registration.
    - Bound to the invited email address.

### 3. Background AI processing

* Should look at the workouts performed, weight and meal planning and provide feedback.
* Runs once a day and provides the feedback as a notification.
* AI implementation: To be determined
