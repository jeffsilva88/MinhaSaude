from functools import wraps

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect
from django.utils import timezone
from django.views.decorators.cache import never_cache

from apps.accounts.services import ordinary


def personal(view):
    @never_cache
    @login_required
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if not ordinary(request.user):
            raise PermissionDenied
        profile = getattr(request.user, "health_profile", None)
        if not profile:
            return redirect("profile")
        with timezone.override(profile.timezone):
            return view(request, profile, *args, **kwargs)

    return wrapper
