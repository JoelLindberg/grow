from config import __version__


def project_version(request):
    """
    Expose the application version string and user locale formatting preferences to all templates.
    """
    decimal_separator = ","
    user = getattr(request, "user", None)
    if user is not None and user.is_authenticated:
        profile = getattr(user, "profile", None)
        if profile is not None and profile.decimal_separator in (",", "."):
            decimal_separator = profile.decimal_separator

    return {
        "APP_VERSION": f"v{__version__}",
        "APP_VERSION_RAW": __version__,
        "USER_DECIMAL_SEPARATOR": decimal_separator,
    }

