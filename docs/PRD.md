# Product Requirements Document - GROW

## Vision
*If you are strong, you have to be kind.*  
*A strong body and mind to be kind.*
*Strong Body - Strong Mind*

**The stronger you get, the kinder you become**

"Cultivating a strong body and mind creates the foundation necessary to be kind. When you are physically resilient and mentally balanced, you manage stress better, allowing you to extend genuine empathy and compassion to others without depleting your own energy."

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
    - Implements `Workouts` according to user selection
    - The user will be able to assign `Workouts` at recurring intervals (daily, weekly, monthly).
    - The `Schedule` is a major feature and might later extend to be used for the plant based meal planning as well.
    - The user should be able to see an overview of one week of the schedule.
    - The overview should be based on a vertical workflow in order to fit the mobile first approach.
    - The user should be able to change the preferred start of the week (e.g. Monday - Sunday or Sunday - Saturday). This is done in the user profile settings. Use Monday as the default.
* Workout result tracking **Prioritized feature**
    - Tracks results of workouts
        - If all goals were completed or not
        - Well rested or not. This can help guiding the user to implement more rest days.
        - Any notes the user wants to add
* Plant based meal planning
    - Foods that (when combined) make up full amino acid chains
    - Protein calculation per meal
    - Protein calculation per day
* Weight Tracking
    - Allow the user to enter his/her weight at any point of time. Time can be altered by the user when entering the weight.
    - A graph view page should be available showing the weight trends.
* Regional & Profile Settings (US & European Formats)
    - Profile settings page (`/accounts/profile/`) supporting both US and European conventions, with **European defaults**:
        - **Start of week**: Monday–Sunday (European default) or Sunday–Saturday (US).
        - **Decimal separator**: Comma (`,`, European default) or dot (`.`, US/International) for weight display. Both `,` and `.` must always be accepted on input for body weight and exercise weights.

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
