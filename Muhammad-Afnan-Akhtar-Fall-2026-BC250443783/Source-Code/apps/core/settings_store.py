"""Editable platform settings with safe fallbacks.

Every read falls back to the value in Django settings, so the site keeps working before the table exists
(for example while running makemigrations) and if the database is briefly unavailable.
"""
from django.conf import settings
from django.core.cache import cache

CACHE_KEY = "ewp.system_settings"
TRUE = {"1", "true", "yes", "on"}


def defaults():
    return {
        "platform_name": settings.PLATFORM_NAME,
        "platform_tagline": settings.PLATFORM_TAGLINE,
        "show_demo_banner": "1" if settings.DEMO_MODE else "0",
        "email_notifications": "1" if settings.EMAIL_NOTIFICATIONS else "0",
        "recheck_on_late_approval": "1",
    }


def _load():
    data = cache.get(CACHE_KEY)
    if data is None:
        data = {}
        try:
            from .models import SystemSetting
            data = dict(SystemSetting.objects.values_list("key", "value"))
        except Exception:  # table missing or database unavailable
            data = {}
        cache.set(CACHE_KEY, data, 60)
    return data


def get(key, default=None):
    value = _load().get(key)
    if value is None:
        value = defaults().get(key, default)
    return value


def get_bool(key):
    return str(get(key, "0")).strip().lower() in TRUE


def save_many(values, user=None):
    """Persist {key: value}; returns the list of keys whose value actually changed."""
    from .models import SystemSetting

    current = {k: get(k) for k in values}
    changed = []
    for key, value in values.items():
        text = "1" if value is True else "0" if value is False else str(value)
        if str(current.get(key)) == text:
            continue
        SystemSetting.objects.update_or_create(key=key, defaults={"value": text, "updated_by": user})
        changed.append(key)
    cache.delete(CACHE_KEY)
    return changed
