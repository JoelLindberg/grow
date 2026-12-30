from django import template

register = template.Library()


@register.filter
def fmt_dec(value, sep=","):
    """
    Format a numeric value without unnecessary trailing zeros using the given
    decimal separator (',' or '.').
    """
    if value is None or value == "":
        return ""
    try:
        num = float(str(value).strip().replace(",", "."))
    except (ValueError, TypeError):
        return str(value)
    text = f"{num:.2f}".rstrip("0").rstrip(".")
    if sep == ",":
        text = text.replace(".", ",")
    return text


@register.filter
def fmt_weight(value, sep=","):
    """
    Format a weight in kg using the user's decimal separator, or 'Bodyweight' if None/0.
    """
    if value is None or value == "":
        return "Bodyweight"
    try:
        num = float(str(value).strip().replace(",", "."))
    except (ValueError, TypeError):
        return str(value)
    if num <= 0:
        return "Bodyweight"
    text = f"{num:.2f}".rstrip("0").rstrip(".")
    if sep == ",":
        text = text.replace(".", ",")
    return f"{text} kg"
