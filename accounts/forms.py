from django import forms
from django.contrib.auth.forms import AuthenticationForm

from accounts.models import UserProfile


class GymAuthenticationForm(AuthenticationForm):
    """
    High-contrast, mobile-friendly authentication form.
    Touch targets meet the minimum 48px standard for gym usability.
    """

    username = forms.CharField(
        label="Username",
        widget=forms.TextInput(
            attrs={
                "class": "input-gym",
                "placeholder": "Enter your username",
                "autocomplete": "username",
                "autocapitalize": "none",
                "autocorrect": "off",
                "spellcheck": "false",
                "id": "id_username",
            }
        ),
    )
    password = forms.CharField(
        label="Password",
        widget=forms.PasswordInput(
            attrs={
                "class": "input-gym pr-12",
                "placeholder": "Enter your password",
                "autocomplete": "current-password",
                "id": "id_password",
            }
        ),
    )


class FlexibleDecimalField(forms.DecimalField):
    """
    DecimalField that accepts both comma (',') and dot ('.') as the decimal separator.
    """

    def to_python(self, value):
        if isinstance(value, str):
            value = value.strip().replace(",", ".")
        return super().to_python(value)


class UserProfileForm(forms.ModelForm):
    """
    Form for editing user preferences, body measurements (height),
    and long-term goals (target weight + multi-choice focus areas).
    """

    height_cm = FlexibleDecimalField(
        max_digits=5,
        decimal_places=1,
        required=False,
        label="Height (cm)",
        widget=forms.TextInput(
            attrs={
                "class": "input-gym",
                "inputmode": "decimal",
                "placeholder": "e.g., 180",
                "autocomplete": "off",
            }
        ),
    )

    target_weight_kg = FlexibleDecimalField(
        max_digits=5,
        decimal_places=2,
        required=False,
        label="Goal Weight (kg)",
        widget=forms.TextInput(
            attrs={
                "class": "input-gym",
                "inputmode": "decimal",
                "placeholder": "e.g., 78,0",
                "autocomplete": "off",
            }
        ),
    )

    long_term_goals = forms.MultipleChoiceField(
        choices=UserProfile.GOAL_CHOICES,
        required=False,
        label="Long-Term Goals",
        widget=forms.CheckboxSelectMultiple(),
    )

    class Meta:
        model = UserProfile
        fields = [
            "height_cm",
            "target_weight_kg",
            "long_term_goals",
            "week_start_day",
            "decimal_separator",
        ]
        widgets = {
            "week_start_day": forms.Select(attrs={"class": "input-gym cursor-pointer"}),
            "decimal_separator": forms.Select(attrs={"class": "input-gym cursor-pointer"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk:
            sep = self.instance.decimal_separator or ","
            if self.instance.height_cm is not None:
                formatted_h = f"{self.instance.height_cm:.1f}".rstrip("0").rstrip(".")
                if sep == ",":
                    formatted_h = formatted_h.replace(".", ",")
                self.initial["height_cm"] = formatted_h
            if self.instance.target_weight_kg is not None:
                formatted_w = f"{self.instance.target_weight_kg:.2f}".rstrip("0").rstrip(".")
                if sep == ",":
                    formatted_w = formatted_w.replace(".", ",")
                self.initial["target_weight_kg"] = formatted_w
            self.initial["long_term_goals"] = list(self.instance.long_term_goals or [])

    def clean_height_cm(self):
        val = self.cleaned_data.get("height_cm")
        if val is None:
            return None
        if val < 50 or val > 260:
            raise forms.ValidationError("Height must be between 50 cm and 260 cm.")
        return val

    def clean_target_weight_kg(self):
        val = self.cleaned_data.get("target_weight_kg")
        if val is None:
            return None
        if val < 20 or val > 400:
            raise forms.ValidationError("Goal weight must be between 20 kg and 400 kg.")
        return val

    def clean_long_term_goals(self):
        selected = self.cleaned_data.get("long_term_goals") or []
        valid_keys = {key for key, _ in UserProfile.GOAL_CHOICES}
        cleaned = []
        for item in selected:
            if item in valid_keys and item not in cleaned:
                cleaned.append(item)
        return cleaned
