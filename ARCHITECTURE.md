# Architecture

# Target

* Web App (PWA)
    - Mobile-first, installable to home screen
    - Offline-resilient workout logging for gym environments with poor connectivity
    - **Weekly-Only Planning Scope**: Both workout scheduling and plant-based nutrition planning operate strictly on a weekly cycle, keeping the UX lightweight while supplying structured weekly inputs and long-term goals for future AI feedback.

# Hosting

* Hardware:
    - CPU: 1 vCPU
    - RAM: 1GB
    - Storage: 2GB
    - Traffic per month: 50GB
* Software:
    - Python: 3.12.14
    - WSGI only (no async runtime required)
* Database:
    - MariaDB: 11.4.13


# Technology Stack & Rationale

| Layer | Technology | Rationale & Responsibility |
| :--- | :--- | :--- |
| **Backend & Core** | **Django 5.x** | Monolithic WSGI architecture. Idles under ~100MB RAM, perfectly matching the 1GB constraint. Handles routing, business logic, ORM, and migrations. |
| **Auth** | **Django Auth** | Battle-tested session-based authentication with HTTP-only secure cookies and native CSRF protection. User onboarding is invite-only via secure, time-limited cryptographic URL tokens. |
| **Admin Back-office** | **Django Admin** | Free, powerful management interface for curating exercise databases, plant-based food catalogs, and amino acid profiles. |
| **Database Driver** | **`mysqlclient`** | High-performance C-extension driver for MariaDB 11.4 with connection pooling. This might not work, and we might need to replace it with a Python driver due to the host not having the necessary build tools. |
| **Server Interactivity** | **HTMX** | Declarative AJAX swaps (completing exercises, updating schedules, dashboard widget refreshes) without full-page reloads. |
| **Client Interactivity** | **Alpine.js** | Lightweight (~15kb) client-side reactive state for immediate UI response: `+`/`-` set/rep counters, rest timers, and stopwatches. |
| **Styling** | **Tailwind CSS** | Mobile-first utility styling optimized for gym usability (large touch targets, high-contrast dark mode). |
| **PWA & Offline** | **Service Worker + Cache / IndexedDB** | App manifest for home-screen installation; Service Worker for static asset caching; `localStorage`/IndexedDB via Alpine for active workout resilience when offline. |


## Project Structure

```
grow/
├── config/          # Django project settings, URLs, WSGI
├── workouts/        # Workout plans, schedules, session logging
├── nutrition/       # Meal planning, food items, amino acid profiles
├── templates/       # Shared HTML templates (base.html, partials)
├── static/          # Static assets (CSS, JS, images)
└── docs/            # Product spec (PRD.md) and user flows
```

# System Architecture

```mermaid
flowchart TD
    subgraph Client["Client (PWA / Mobile Browser)"]
        SW["Service Worker<br/>(Asset Cache & Offline Fallback)"]
        UI["DOM / HTML Shell"]
        Alpine["<b>Alpine.js</b><br/>• Set/Rep +/- counters<br/>• Rest timers / stopwatches<br/>• Local session storage"]
        HTMX["<b>HTMX Engine</b><br/>• Partial HTML swaps<br/>• Background POSTs (mark set complete)<br/>• Dashboard widget updates"]
        
        UI <--> Alpine
        UI <--> HTMX
        HTMX <--> SW
    end

    subgraph Server["Server (1GB RAM)"]
        WSGI["WSGI Server (Gunicorn / uWSGI)"]
        
        subgraph DjangoApp["Django Application"]
            Auth["Django Auth & Session Middleware"]
            Views["Views & Partial Template Renderers"]
            Admin["Django Admin (Food & Exercise Catalogs)"]
            ORM["Django ORM"]
        end
        
        WSGI --> Auth
        Auth --> Views
        Auth --> Admin
        Views --> ORM
        Admin --> ORM
    end

    subgraph Database["MariaDB 11.4"]
        DB[(Relational Tables)]
        ORM <--> DB
    end

    SW <-->|"HTTPS (HTML Partials / Form POSTs)"| WSGI
```


# Interactivity Division: HTMX vs. Alpine.js

To keep the application fast, responsive, and resilient on mobile connections, interactivity responsibilities are strictly separated:

```mermaid
flowchart LR
    subgraph AlpineScope["Alpine.js (Client-Only / Zero Latency)"]
        A1["Increment / Decrement Reps (+ / -)"]
        A2["Increment / Decrement Weight (+ / -)"]
        A3["Rest Countdown Timer & Sound/Vibrate Alert"]
        A4["Persist Active Workout to localStorage"]
    end

    subgraph HTMXScope["HTMX (Server Sync / Partial HTML)"]
        H1["Check off set / exercise (POST & swap badge)"]
        H2["Postpone / Skip workout for today"]
        H3["Load dashboard widgets asynchronously"]
        H4["Submit finalized workout session to history"]
    end

    AlpineScope -.->|"Triggers server save when set confirmed"| HTMXScope
```


# Data Modeling & Relations

Unlike decoupled token architectures, Django provides full relational integrity, foreign key cascades, and database-level constraints.

```mermaid
erDiagram
    User ||--|| UserProfile : configures
    User ||--o{ Workout : owns
    User ||--o{ WorkoutSchedule : schedules
    User ||--o{ WorkoutLog : logs
    User ||--o{ WeightEntry : logs
    User ||--o{ Meal : plans
    User ||--o{ UserInvitation : invites

    Workout ||--o{ WorkoutExercise : contains
    Workout ||--o{ WorkoutSchedule : assigned_to
    Exercise ||--o{ WorkoutExercise : defines
    Workout ||--o{ WorkoutLog : references

    Meal ||--o{ MealIngredient : contains
    FoodItem ||--o{ MealIngredient : used_in

    User {
        int id PK
        string username
        string email
    }

    UserProfile {
        int id PK
        int user_id FK
        string week_start_day
        string decimal_separator
        decimal height_cm
        decimal target_weight_kg
        json long_term_goals
    }

    UserInvitation {
        int id PK
        int invited_by_id FK
        string email
        string token
        datetime created_at
        datetime expires_at
        datetime accepted_at
    }

    Exercise {
        int id PK
        string slug UK
        string name UK
        string muscle_group
        json secondary_muscle_groups
        bool is_core
        string description
    }

    Workout {
        int id PK
        int user_id FK
        string name
        string description
        json scheduled_days
    }

    WorkoutExercise {
        int id PK
        int workout_id FK
        int exercise_id FK
        int target_sets
        int target_reps
        decimal target_weight_kg
        int order
    }

    WorkoutSchedule {
        int id PK
        int user_id FK
        int workout_id FK
        int day_of_week
        string recurrence
        bool is_active
    }

    WorkoutLog {
        int id PK
        int user_id FK
        int workout_id FK
        string workout_name
        date date
        string status
        bool all_goals_completed
        bool well_rested
        string notes
        json exercise_data
        datetime completed_at
    }

    WeightEntry {
        int id PK
        int user_id FK
        decimal weight_kg
        datetime recorded_at
        string notes
    }

    FoodItem {
        int id PK
        string slug UK
        string name UK
        string category
        bool is_core
        int default_serving_g
        string default_serving_label
        decimal calories_kcal
        decimal protein_g
        decimal carbs_g
        decimal fat_g
        decimal saturated_fat_g
        decimal fiber_g
        decimal omega3_g
        decimal omega6_g
        json amino_acids_mg
        json micronutrients
    }

    Meal {
        int id PK
        int user_id FK
        string name
        string meal_type
        int times_per_week
        bool is_active
        string notes
    }

    MealIngredient {
        int id PK
        int meal_id FK
        int food_item_id FK
        decimal servings
        int order
    }
```

### Core Exercise Catalog (`core_exercises.json`)
- **Source of truth**: Repo-managed exercises live in `workouts/data/core_exercises.json`.
- **Safe renames (`slug`)**: Sync matches on `slug` first, so updating an exercise's `name` or `description` updates the existing row in place without breaking workout references.
- **Custom vs. core (`is_core`)**: Synced entries are marked `is_core=True`; user-created exercises (`is_core=False`) are left untouched.
- **Categories**: `muscle_group` is the primary group (used for volume summaries); `secondary_muscle_groups` lists extra groups for compound lifts and search filtering.
- **How to sync**: Run `python manage.py sync_exercises` or click **Sync Core Exercises** in Django Admin (`/admin/workouts/exercise/`).

### Core Food Catalog (`core_foods.json`)
- **Source of truth**: Repo-managed plant-based foods live in `nutrition/data/core_foods.json` with approximate per-100g nutritional data (macros, fiber, omega-3/6 fats, all 9 essential amino acids in mg, and key plant-based vitamins/minerals) plus a typical rough serving size (`default_serving_g` and `default_serving_label`).
- **Safe renames (`slug`)**: Sync matches on `slug` first, then case-insensitive `name`, updating existing rows in place without breaking references in saved `MealIngredient` rows.
- **Custom vs. core (`is_core`)**: Synced entries are marked `is_core=True`; user-created custom foods (`is_core=False`) are left untouched.
- **Relaxed weekly calculation**: Each active `Meal` has a `times_per_week` frequency (`1`–`7`). Weekly totals sum `ingredient_nutrients * times_per_week`, and daily averages divide by `7` to estimate whether any essential amino acids, macros, fiber, fats, vitamins, or minerals are running low across the week.
- **How to sync**: Run `python manage.py sync_foods` or click **Sync Core Foods** in Django Admin (`/admin/nutrition/fooditem/`).


# User Onboarding & Invite-Only Architecture

To prevent platform spam and avoid the overhead of open self-service registration, new accounts can only be created via invitation.

### Security Principles:
1. **Unguessable Tokens (High Entropy)**:
   - Instead of guessable IDs, the invite URL uses a cryptographically secure, random URL-safe string generated via Python's `secrets.token_urlsafe(32)` (256 bits of entropy).
   - This makes brute-force enumeration computationally impossible (e.g., `https://grow.app/register/dGhpcy1pcy1hLWNyeXB0by1zZWN1cmUtdG9rZW4/`).
2. **Time Constraints (TTL / Expiration)**:
   - Every invitation stores an `expires_at` timestamp (default: 48 to 72 hours).
   - If an invitee attempts to register with an expired link, the server rejects the request and prompts them to request a renewed invite.
3. **Single-Use Enforcement**:
   - The token is immediately marked `accepted_at = timezone.now()` upon successful user creation, preventing link reuse or replay.
4. **Email Binding**:
   - The invitation is tied to the recipient's email address in `UserInvitation`. The registration form locks the email field so the token cannot be transferred to an arbitrary address.
5. **Admin Panel Management**:
   - Django Admin provides actions to issue new invites, track pending vs. accepted invitations, and revoke compromised or unredeemed invitations.


# Workout Execution & Offline Resilience Flow

```mermaid
sequenceDiagram
    autonumber
    actor User as Member (Gym)
    participant UI as Alpine.js / DOM
    participant SW as Service Worker / LocalStorage
    participant Django as Django WSGI Server
    participant DB as MariaDB

    User->>UI: Start today's workout
    alt Online
        UI->>Django: GET /workouts/today/session/
        Django->>DB: Fetch exercises & target sets
        Django-->>UI: Render workout template + Alpine initial state
    else Offline (Cached)
        SW-->>UI: Serve cached shell & load last known workout state
    end

    loop Each Exercise / Set
        User->>UI: Tap + / - to adjust reps/weight
        UI->>UI: Instant local reactive update (Alpine.js)
        UI->>SW: Save active workout draft to localStorage
        User->>UI: Check set completed
        UI->>UI: Start Alpine rest countdown timer
        opt If Online
            UI->>Django: hx-post="/workouts/set/{id}/complete/"
            Django->>DB: Save set progress
            Django-->>UI: Return updated badge / completion status
        end
    end

    User->>UI: Finish Workout
    alt Online
        UI->>Django: hx-post="/workouts/session/finish/"
        Django->>DB: Commit session & calculate volume
        Django-->>UI: Swap to Summary & Kindness reflection view
        UI->>SW: Clear active workout from localStorage
    else Offline
        UI->>SW: Queue finished session in IndexedDB
        UI-->>User: "Workout saved locally! Will sync when connection restores."
    end
```


# Progressive Web App (PWA) Specifications

1. **Web App Manifest (`manifest.json`)**:
   - `display: "standalone"`
   - `start_url: "/dashboard/"`
   - `theme_color`: High contrast dark slate (e.g., `#0f172a`)
   - Adaptive icons (`192x192`, `512x512`)
2. **Service Worker Caching**:
   - **Static Core Assets (Cache-First)**: Tailwind CSS bundle, Alpine.js, HTMX, icon sprites.
   - **Workout App Shell (Stale-While-Revalidate)**: Quick launch even when entering gym basements.
   - **Active State (`localStorage`)**: Alpine `$persist` or a minimal store preserves rep counts, set completions, and timer states across page reloads or app switching.


# Testing Strategy

* **Django Backend & Models:**
    * `pytest-django` or native `django.test.TestCase`
    * Test workout completion workflows, scheduling intervals, and amino acid protein calculations.
    * Client test runner (`django.test.Client`) to verify HTMX partial views return status 200 and expected HTML snippets.
* **Frontend End-to-End (E2E):**
    * **Playwright**:
        - Verify PWA installability and manifest loading.
        - Test Alpine.js interactions (reps increment, rest timer countdown).
        - Test HTMX set-completion partial swaps and session finalization.
