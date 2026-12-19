from zoneinfo import ZoneInfo

from django.conf import settings
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone

from apps.accounts.models import CustomUser, HealthProfile
from apps.accounts.services import ordinary
from apps.audit import services as audit
from core.forms import SimulationForm

from .forms import ProfileForm, RecordForm
from .models import BloodPressureHealthProfile, BloodPressureRecord


def require_access(actor: CustomUser) -> None:
    if not settings.PRESSURE_SIMULATION or not ordinary(actor):
        raise PermissionDenied


def _form(
    profile: HealthProfile, pk: int | None, setup: bool, data=None
) -> SimulationForm:
    if setup:
        current = BloodPressureHealthProfile.objects.filter(profile=profile).first()
        return ProfileForm(
            data, instance=current or BloodPressureHealthProfile(profile=profile)
        )
    item = (
        get_object_or_404(BloodPressureRecord, profile=profile, pk=pk)
        if pk is not None
        else BloodPressureRecord(profile=profile)
    )
    return RecordForm(data, instance=item)


def _snapshot(form: SimulationForm) -> dict:
    obj = form.instance
    result = {}
    for field in form._meta.fields:
        if field == "symptoms":
            result["Sintomas"] = list(
                obj.symptoms.order_by("code").values_list("name", flat=True)
            )
        else:
            display = getattr(obj, f"get_{field}_display", None)
            result[str(form.fields[field].label)] = (
                display() if display else getattr(obj, field)
            )
    return result


def entry(actor: CustomUser, pk: int | None, setup: bool, data=None) -> SimulationForm:
    require_access(actor)
    if data is None:
        return _form(actor.health_profile, pk, setup)
    with transaction.atomic():
        profile = get_object_or_404(
            HealthProfile.objects.select_for_update(), user=actor
        )
        with timezone.override(ZoneInfo(profile.timezone)):
            form = _form(profile, pk, setup, data)
            obj = form.instance
            before = _snapshot(form) if obj.pk else {}
            if not form.is_valid():
                return form
            if (
                not setup
                and BloodPressureRecord.objects.filter(
                    profile=profile,
                    measurement_date=obj.measurement_date,
                    period=obj.period,
                )
                .exclude(pk=obj.pk)
                .exists()
            ):
                form.add_error(
                    "period",
                    "Já há uma medição neste período. Corrija o registro existente.",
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
                _snapshot(form),
                form.cleaned_data.get(
                    "reason",
                    "Perfil de pressão arterial"
                    if setup
                    else "Registro de pressão arterial",
                ),
            )
            return form
