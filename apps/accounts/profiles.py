import secrets
from decimal import Decimal
from zoneinfo import ZoneInfo, available_timezones

from django import forms
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.utils import timezone

from apps.audit import services as audit
from apps.body_metrics.models import WeightGoal

from .models import CustomUser, DeletionRequest, HealthProfile
from .services import digest, ordinary


class ProfileForm(forms.Form):
    full_name = forms.CharField(label="Nome completo", max_length=255)
    birth_date = forms.DateField(
        label="Data de nascimento",
        widget=forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}),
    )
    height_cm = forms.DecimalField(
        label="Altura (cm)", max_digits=6, decimal_places=2, min_value=Decimal("0.01")
    )
    initial_weight_kg = forms.DecimalField(
        label="Peso inicial (kg)",
        max_digits=7,
        decimal_places=3,
        min_value=Decimal("0.001"),
    )
    target_weight = forms.DecimalField(
        label="Peso desejado (kg)",
        max_digits=7,
        decimal_places=3,
        min_value=Decimal("0.001"),
    )
    health_goals = forms.CharField(
        label="Objetivos", max_length=1500, widget=forms.Textarea
    )
    timezone = forms.ChoiceField(
        label="Fuso horário",
        choices=[
            (z, z) for z in sorted(available_timezones()) if not z.startswith("right/")
        ],
    )
    reason = forms.CharField(label="Motivo da correção", max_length=500)
    confirm = forms.BooleanField(label="Confirmo a correção dos dados")
    version = forms.CharField(widget=forms.HiddenInput)

    def __init__(self, user, profile, data=None):
        initial = {"full_name": user.full_name, "timezone": "America/Manaus"}
        if profile:
            initial.update(
                {
                    k: getattr(profile, k)
                    for k in (
                        "birth_date",
                        "height_cm",
                        "initial_weight_kg",
                        "health_goals",
                        "timezone",
                    )
                }
            )
            initial.update(
                target_weight=profile.weightgoal_set.get(status="active").target_weight,
                version=profile.updated_at.isoformat(),
            )
        super().__init__(data, initial=initial)
        if profile:
            for key in ("height_cm", "target_weight"):
                self.fields[key].disabled = True
        else:
            for key in ("reason", "confirm", "version"):
                del self.fields[key]

    def clean(self):
        data = super().clean()
        birth = data.get("birth_date")
        if birth and data.get("timezone"):
            today = timezone.localdate(timezone=ZoneInfo(data["timezone"]))
            age = (
                today.year
                - birth.year
                - ((today.month, today.day) < (birth.month, birth.day))
            )
            if age < 18:
                self.add_error(
                    "birth_date",
                    "O perfil está disponível apenas para pessoas com 18 anos ou mais.",
                )
        return data


def snapshot(user: CustomUser, p: HealthProfile, goal: WeightGoal) -> dict:
    return {
        "Nome": user.full_name,
        "Nascimento": p.birth_date,
        "Altura (cm)": p.height_cm,
        "Peso inicial (kg)": p.initial_weight_kg,
        "Peso desejado (kg)": goal.target_weight,
        "Objetivos": p.health_goals,
        "Fuso": p.timezone,
    }


@transaction.atomic
def submit(user: CustomUser, data) -> tuple[ProfileForm, str | None]:
    actor = CustomUser.objects.select_for_update().get(pk=user.pk)
    if not ordinary(actor):
        raise PermissionDenied
    profile = HealthProfile.objects.select_for_update().filter(user=actor).first()
    form = ProfileForm(actor, profile, data)
    if not form.is_valid():
        return form, None
    values = form.cleaned_data
    key = None
    if profile:
        if values["version"] != profile.updated_at.isoformat():
            form.add_error(None, "Perfil alterado. Recarregue antes de corrigir.")
            return form, None
        goal = profile.weightgoal_set.select_for_update().get(status="active")
        before = snapshot(actor, profile, goal)
    else:
        key = secrets.token_urlsafe(32)
        profile = HealthProfile(
            user=actor,
            height_cm=values["height_cm"],
            recovery_digest=digest("profile", key),
        )
        goal = WeightGoal(
            target_weight=values["target_weight"],
            start_date=timezone.localdate(timezone=ZoneInfo(values["timezone"])),
        )
        before = {}
    actor.full_name = values["full_name"]
    for field in ("birth_date", "initial_weight_kg", "health_goals", "timezone"):
        setattr(profile, field, values[field])
    after = snapshot(actor, profile, goal)
    if before == after:
        form.add_error(None, "Nenhuma alteração informada.")
        return form, None
    actor.save(update_fields=["full_name", "updated_at"])
    profile.save()
    goal.profile = profile
    goal.starting_weight = profile.initial_weight_kg
    goal.type = (
        "maintain"
        if goal.starting_weight == goal.target_weight
        else ("gain" if goal.starting_weight < goal.target_weight else "lose")
    )
    goal.save()
    audit.record(
        actor,
        profile,
        "health_profile",
        profile.pk,
        "create" if key else "correct",
        before,
        after,
        values.get("reason", "Criação do perfil"),
    )
    return form, key


@transaction.atomic
def request_deletion(user: CustomUser) -> None:
    actor = CustomUser.objects.select_for_update().get(pk=user.pk)
    if not ordinary(actor):
        raise PermissionDenied
    item, created = DeletionRequest.objects.get_or_create(user=actor, status="pending")
    if created:
        audit.record(
            actor,
            HealthProfile.objects.filter(user=actor).first(),
            "deletion_request",
            item.pk,
            "request",
            {},
            {"Exclusão": "Pendente"},
            "Solicitação do titular",
        )
