from zoneinfo import ZoneInfo

from django.db import transaction
from django.http import Http404
from django.shortcuts import get_object_or_404
from django.utils import timezone

from apps.accounts.models import CustomUser, HealthProfile
from apps.audit import services as audit
from apps.goals.services import save_goal

from .forms import ActivityForm, DurationForm, FrequencyForm
from .models import ActivityRecord
from .selectors import DOMAIN, METRICS, check, goals


def _form(profile: HealthProfile, kind: str, pk: int | None, data):
    if kind in METRICS:
        current = (
            goals(profile).filter(metric=METRICS[kind][0], status="active").first()
        )
        return {"frequency": FrequencyForm, "duration": DurationForm}[kind](
            data, current
        )
    if kind != "record":
        raise Http404
    record = (
        get_object_or_404(ActivityRecord, profile=profile, pk=pk)
        if pk is not None
        else ActivityRecord(profile=profile)
    )
    return ActivityForm(data, instance=record)


def _snapshot(form: ActivityForm) -> dict:
    record = form.instance
    return {
        str(form.fields[field].label): getattr(
            record,
            "get_" + field + "_display",
            lambda name=field: getattr(record, name),
        )()
        for field in form._meta.fields
    }


def entry(actor: CustomUser, kind: str, pk: int | None, data=None):
    check(actor)
    if data is None:
        return _form(actor.health_profile, kind, pk, None)
    with transaction.atomic():
        profile = get_object_or_404(
            HealthProfile.objects.select_for_update(), user=actor
        )
        with timezone.override(ZoneInfo(profile.timezone)):
            form = _form(profile, kind, pk, data)
            if kind in METRICS:
                if form.is_valid():
                    metric, unit, _ = METRICS[kind]
                    save_goal(actor, profile, form, DOMAIN, metric, unit)
                return form
            before = _snapshot(form) if form.instance.pk else {}
            if form.is_valid():
                after = _snapshot(form)
                if before == after:
                    form.add_error(None, "Nenhuma alteração informada.")
                else:
                    obj = form.save()
                    audit.record(
                        actor,
                        profile,
                        "activity_record",
                        obj.pk,
                        "correct" if before else "create",
                        before,
                        after,
                        form.cleaned_data.get("reason", "Registro de atividade física"),
                    )
            return form
