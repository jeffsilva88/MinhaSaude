from zoneinfo import ZoneInfo

from django.db import transaction
from django.http import Http404
from django.shortcuts import get_object_or_404
from django.utils import timezone

from apps.accounts.models import CustomUser, HealthProfile
from apps.audit import services as audit
from apps.goals.services import save_goal

from .forms import GoalForm, RecordForm, ReminderForm
from .models import HydrationRecord, HydrationReminder
from .selectors import check, goals, reminders_due


def _form(profile: HealthProfile, kind: str, pk: int | None, data):
    if kind == "goal":
        return GoalForm(data, goals(profile).filter(status="active").first())
    if kind == "reminder":
        obj = HydrationReminder.objects.filter(profile=profile).first()
        return ReminderForm(data, instance=obj or HydrationReminder(profile=profile))
    if kind != "record":
        raise Http404
    obj = (
        get_object_or_404(HydrationRecord, profile=profile, pk=pk)
        if pk is not None
        else HydrationRecord(profile=profile)
    )
    return RecordForm(data, instance=obj)


def _snapshot(form) -> dict:
    return {
        str(form.fields[name].label): getattr(form.instance, name)
        for name in form._meta.fields
    }


def entry(actor: CustomUser, kind: str, pk: int | None = None, data=None):
    check(actor)
    if data is None:
        return _form(actor.health_profile, kind, pk, None)
    with transaction.atomic():
        profile = get_object_or_404(
            HealthProfile.objects.select_for_update(), user=actor
        )
        with timezone.override(ZoneInfo(profile.timezone)):
            form = _form(profile, kind, pk, data)
            if kind == "goal":
                if form.is_valid():
                    save_goal(actor, profile, form, "hydration", "daily_volume", "mL")
                return form
            before = _snapshot(form) if form.instance.pk else {}
            if not form.is_valid():
                return form
            after = _snapshot(form)
            if before == after:
                form.add_error(None, "Nenhuma alteração informada.")
                return form
            if kind == "reminder":
                form.instance.dismissed_on = None
            obj = form.save()
            audit.record(
                actor,
                profile,
                obj._meta.model_name,
                obj.pk,
                "correct" if before else "create",
                before,
                after,
                form.cleaned_data.get(
                    "reason",
                    "Lembrete diário"
                    if kind == "reminder"
                    else "Registro de hidratação",
                ),
            )
            return form


@transaction.atomic
def dismiss(actor: CustomUser) -> None:
    check(actor)
    profile = get_object_or_404(HealthProfile.objects.select_for_update(), user=actor)
    if reminders_due(profile):
        obj = HydrationReminder.objects.get(profile=profile)
        obj.dismissed_on = timezone.localdate(timezone=ZoneInfo(profile.timezone))
        obj.save(update_fields=["dismissed_on", "updated_at"])
        audit.record(
            actor,
            profile,
            "hydrationreminder",
            obj.pk,
            "dismiss",
            {},
            {"Dispensado em": obj.dismissed_on},
            "Lembrete dispensado",
        )
