from zoneinfo import ZoneInfo

from django.conf import settings
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone

from apps.accounts.models import CustomUser, HealthProfile
from apps.accounts.services import ordinary
from apps.audit import services as audit

from .forms import ProfileForm, RecordForm, SimulationForm
from .models import GlucoseHealthProfile, GlucoseRecord


def check_access(actor: CustomUser) -> None:
    if not settings.GLUCOSE_SIMULATION or not ordinary(actor):
        raise PermissionDenied


def entry(
    actor: CustomUser, pk: int | None = None, *, setup: bool = False, data=None
) -> SimulationForm:
    check_access(actor)
    if data is None:
        return build_form(actor.health_profile, pk, setup)
    with transaction.atomic():
        profile = get_object_or_404(
            HealthProfile.objects.select_for_update(), user=actor
        )
        with timezone.override(ZoneInfo(profile.timezone)):
            form = build_form(profile, pk, setup, data)
            obj = form.instance
            before = snapshot(form) if obj.pk else {}
            if not form.is_valid():
                return form
            if (
                not setup
                and not obj.pk
                and GlucoseRecord.objects.filter(
                    profile=profile, measurement_date=obj.measurement_date
                ).exists()
            ):
                form.add_error(
                    None,
                    "Já existe uma medição para hoje. Corrija o registro existente.",
                )
                return form
            if before and not set(form.changed_data).intersection(form._meta.fields):
                form.add_error(None, "Nenhuma alteração informada.")
                return form
            form.save()
            audit.record(
                actor,
                profile,
                obj._meta.model_name,
                obj.pk,
                "correct" if before else "create",
                before,
                snapshot(form),
                form.cleaned_data.get(
                    "reason", "Perfil glicêmico" if setup else "Registro de glicemia"
                ),
            )
            return form


def build_form(
    profile: HealthProfile, pk: int | None, setup: bool, data=None
) -> SimulationForm:
    if setup:
        obj = GlucoseHealthProfile.objects.filter(
            profile=profile
        ).first() or GlucoseHealthProfile(profile=profile)
        return ProfileForm(data, instance=obj)
    obj = (
        get_object_or_404(GlucoseRecord, profile=profile, pk=pk)
        if pk is not None
        else GlucoseRecord(profile=profile)
    )
    return RecordForm(data, instance=obj)


def snapshot(form: SimulationForm) -> dict:
    obj = form.instance
    result = {}
    for name in form._meta.fields:
        if name == "meal":
            result["Refeição"] = obj.meal_id
            continue
        if name == "symptoms":
            result["Sintomas"] = list(
                obj.symptoms.order_by("code").values_list("code", flat=True)
            )
        else:
            result[str(form.fields[name].label)] = getattr(obj, name)
    return result
