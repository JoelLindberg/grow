from django.contrib import messages
from django.contrib.auth import logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.shortcuts import redirect, render
from django.views import View

from accounts.forms import GymAuthenticationForm, UserProfileForm
from accounts.models import UserProfile


class UserLoginView(LoginView):
    """
    Custom login view using the high-contrast gym theme
    and touch-friendly input styling.
    """

    form_class = GymAuthenticationForm
    template_name = "accounts/login.html"
    redirect_authenticated_user = True


class UserLogoutView(View):
    """
    Clean logout handler supporting both POST and GET requests,
    redirecting to the home page.
    """

    def post(self, request, *args, **kwargs):
        logout(request)
        return redirect("/")

    def get(self, request, *args, **kwargs):
        logout(request)
        return redirect("/")


@login_required
def profile_view(request):
    """
    User profile preferences page:
    - Preferred start of the week (Monday vs Sunday)
    - Preferred decimal separator (Comma vs Dot; both accepted on input)
    """
    profile, _ = UserProfile.objects.get_or_create(user=request.user)

    if request.method == "POST":
        form = UserProfileForm(request.POST, instance=profile)
        if form.is_valid():
            form.save()
            messages.success(request, "Profile settings saved.")
            return redirect("profile")
    else:
        form = UserProfileForm(instance=profile)

    return render(
        request,
        "accounts/profile.html",
        {
            "profile": profile,
            "form": form,
        },
    )
