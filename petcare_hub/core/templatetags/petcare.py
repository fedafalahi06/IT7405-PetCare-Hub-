"""Small template helpers used across the site."""
from django import template

register = template.Library()

BADGES = {
    "pending": "warning", "placed": "warning",
    "confirmed": "primary", "processing": "primary", "in_progress": "info", "shipped": "info",
    "completed": "success", "delivered": "success",
    "cancelled": "secondary",
}
ICONS = {"food": "bi-basket2", "toys": "bi-balloon-heart", "beds": "bi-house-heart",
         "collars": "bi-link-45deg", "health": "bi-capsule"}
SPECIES = {"dog": "🐶", "cat": "🐱", "bird": "🐦", "rabbit": "🐰", "other": "🐾"}


@register.filter
def badge(status):
    return BADGES.get(status, "secondary")


@register.filter
def category_icon(category):
    return ICONS.get(category, "bi-bag")


@register.filter
def species_emoji(species):
    return SPECIES.get(species, "🐾")


@register.filter
def bhd(value):
    try:
        return f"BHD {value:,.3f}"
    except (TypeError, ValueError):
        return value
