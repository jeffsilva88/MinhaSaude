from decimal import Decimal

from django import forms
from django.utils import timezone

from apps.goals.forms import VersionedGoalForm
from core.forms import SimulationForm

from .models import ActivityRecord


class ActivityForm(SimulationForm):
    class Meta:
        model = ActivityRecord
        fields = [
            "type",
            "started_at",
            "duration_min",
            "intensity",
            "distance_km",
            "energy_kcal",
            "energy_kind",
            "energy_source",
        ]
        widgets = {
            "started_at": forms.DateTimeInput(
                format="%Y-%m-%dT%H:%M:%S", attrs={"type": "datetime-local", "step": 1}
            ),
            "type": forms.TextInput(attrs={"placeholder": "Ex.: Caminhada"}),
            "energy_source": forms.TextInput(
                attrs={"placeholder": "Ex.: relógio, painel da bicicleta"}
            ),
        }
        help_texts = {
            "energy_kcal": "Se informar kcal, escolha o tipo e indique a fonte. Deixe os três campos vazios se não tiver o valor."
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if not self.instance.pk:
            self.initial["started_at"] = timezone.now().replace(microsecond=0)
        for key in ("duration_min", "distance_km", "energy_kcal"):
            self.fields[key].widget.attrs["min"] = "0.001"

    def clean_started_at(self):
        at = self.cleaned_data["started_at"]
        if (
            at > timezone.now()
            or timezone.localdate(at) < self.instance.profile.birth_date
        ):
            raise forms.ValidationError(
                "Informe um início entre o nascimento e o momento atual."
            )
        return at

    def clean(self):
        data = super().clean()
        for key in ("duration_min", "distance_km", "energy_kcal"):
            if data.get(key) is not None and data[key] <= 0:
                self.add_error(key, "Informe um valor positivo.")
        if data.get("energy_kcal") is not None:
            if not data.get("energy_source"):
                self.add_error("energy_source", "Identifique a fonte do valor.")
            if not data.get("energy_kind"):
                self.add_error("energy_kind", "Escolha entre informada e estimada.")
        elif data.get("energy_kind") or data.get("energy_source"):
            self.add_error(
                "energy_kcal", "Informe o gasto em kcal ou remova o tipo e a origem."
            )
        return data


class FrequencyForm(VersionedGoalForm):
    target = forms.IntegerField(
        label="Dias ativos por semana", min_value=1, max_value=7, required=False
    )
    field_order = ["target", "deactivate", "reason", "synthetic"]


class DurationForm(VersionedGoalForm):
    target = forms.DecimalField(
        label="Minutos por semana",
        min_value=Decimal("0.001"),
        decimal_places=3,
        max_digits=12,
        required=False,
    )
    field_order = ["target", "deactivate", "reason", "synthetic"]
