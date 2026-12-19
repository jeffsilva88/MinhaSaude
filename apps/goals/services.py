from datetime import timedelta

from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.utils import timezone

from apps.accounts.models import CustomUser, HealthProfile
from apps.accounts.services import ordinary
from apps.audit import services as audit

from .forms import VersionedGoalForm
from .models import Goal


@transaction.atomic
def save_goal(
    actor: CustomUser,
    profile: HealthProfile,
    form: VersionedGoalForm,
    domain: str,
    metric: str,
    unit: str,
) -> None:
    current = form.current
    if (
        not ordinary(actor)
        or profile.user_id != actor.pk
        or (
            current
            and (current.profile_id, current.domain, current.metric)
            != (profile.pk, domain, metric)
        )
    ):
        raise PermissionDenied
    label = form.fields["target"].label
    now = timezone.now()
    before = {}
    if current:
        before = {label: current.target}
        now = max(now, current.effective_from + timedelta(microseconds=1))
        current.effective_until = now
        current.status = "closed"
        current.save(update_fields=["effective_until", "status", "updated_at"])
    updated = None
    if not form.cleaned_data.get("deactivate"):
        updated = Goal.objects.create(
            profile=profile,
            domain=domain,
            metric=metric,
            target=form.cleaned_data["target"],
            unit=unit,
            effective_from=now,
        )
    audit.record(
        actor,
        profile,
        "goal",
        (updated or current).pk,
        "change" if current else "create",
        before,
        {label: updated.target if updated else "Encerrada"},
        form.cleaned_data.get("reason", label),
    )
