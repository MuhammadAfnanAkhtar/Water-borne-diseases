from django.contrib.auth.signals import user_logged_in, user_logged_out, user_login_failed
from django.dispatch import receiver

from apps.audit.services import log_event


@receiver(user_logged_in)
def _logged_in(sender, request, user, **kwargs):
    log_event("auth.login", actor=user, request=request, obj=user, summary=f"{user.display_name} signed in")


@receiver(user_logged_out)
def _logged_out(sender, request, user, **kwargs):
    if user is not None:
        log_event("auth.logout", actor=user, request=request, obj=user, summary=f"{user.display_name} signed out")


@receiver(user_login_failed)
def _login_failed(sender, credentials, request=None, **kwargs):
    log_event("auth.login_failed", request=request, object_type="User",
              summary=f"Failed sign-in attempt for '{credentials.get('username', '')}'"[:200])
