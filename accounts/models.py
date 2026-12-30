from django.conf import settings
from django.db import models
from django.db.models.signals import post_save
from django.dispatch import receiver


class UserProfile(models.Model):
    """
    User preferences, body measurements, and long-term goals.
    """

    WEEK_START_CHOICES = [
        ("monday", "Monday – Sunday"),
        ("sunday", "Sunday – Saturday"),
    ]

    DECIMAL_SEPARATOR_CHOICES = [
        (",", "Comma (75,5 kg — European)"),
        (".", "Dot (75.5 kg — International)"),
    ]

    GOAL_CHOICES = [
        ("muscle_gain", "Muscle Gain"),
        ("cardio", "Cardio"),
        ("weight_loss", "Weight Loss"),
    ]

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="profile",
    )
    week_start_day = models.CharField(
        max_length=10,
        choices=WEEK_START_CHOICES,
        default="monday",
        help_text="Preferred start day of the week for schedule overview.",
    )
    decimal_separator = models.CharField(
        max_length=1,
        choices=DECIMAL_SEPARATOR_CHOICES,
        default=",",
        help_text="Preferred decimal separator for displaying weights (both comma and dot are accepted on input).",
    )
    height_cm = models.DecimalField(
        max_digits=5,
        decimal_places=1,
        null=True,
        blank=True,
        help_text="User height in centimeters.",
    )
    target_weight_kg = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Long-term target body weight in kilograms.",
    )
    long_term_goals = models.JSONField(
        default=list,
        blank=True,
        help_text="Selected long-term fitness goals (Muscle Gain, Cardio, Weight Loss).",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "User Profile"
        verbose_name_plural = "User Profiles"

    def __str__(self):
        return f"{self.user.username}'s Profile ({self.week_start_day})"

    @property
    def long_term_goal_labels(self):
        """Return human-readable labels for the user's selected long-term goals."""
        label_map = dict(self.GOAL_CHOICES)
        labels = []
        if not self.long_term_goals:
            return labels
        for goal_key in self.long_term_goals:
            if goal_key in label_map:
                labels.append(label_map[goal_key])
        return labels

    def get_ordered_weekdays(self):
        """
        Returns an ordered list of tuples: (day_index, day_name, day_abbr)
        based on the user's preferred week_start_day.
        Python's date.weekday() uses 0=Monday .. 6=Sunday.
        """
        all_days = [
            (0, "Monday", "Mon"),
            (1, "Tuesday", "Tue"),
            (2, "Wednesday", "Wed"),
            (3, "Thursday", "Thu"),
            (4, "Friday", "Fri"),
            (5, "Saturday", "Sat"),
            (6, "Sunday", "Sun"),
        ]
        if self.week_start_day == "sunday":
            return [all_days[6]] + all_days[0:6]
        return all_days


@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def create_or_save_user_profile(sender, instance, created, **kwargs):
    """Ensure every user automatically has a UserProfile."""
    UserProfile.objects.get_or_create(user=instance)
