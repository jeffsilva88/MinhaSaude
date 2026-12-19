from decimal import Decimal

from django import forms
from django.utils import timezone

from apps.goals.forms import VersionedGoalForm
from core.forms import SimulationForm

from .models import HydrationRecord, HydrationReminder


class RecordForm(SimulationForm):
    class Meta:
        model = HydrationRecord
        fields = ["volume_ml", "consumed_at"]
        widgets = {
            "consumed_at": forms.DateTimeInput(
                format="%Y-%m-%dT%H:%M:%S", attrs={"type": "datetime-local", "step": 1}
            ),
            "volume_ml": forms.NumberInput(attrs={"min": "0.001"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if not self.instance.pk:
            self.initial["consumed_at"] = timezone.now().replace(microsecond=0)

    def clean_volume_ml(self):
        value = self.cleaned_data["volume_ml"]
        if value <= 0:
            raise forms.ValidationError("Informe um volume positivo.")
        return value

    def clean_consumed_at(self):
        value = self.cleaned_data["consumed_at"]
        if (
            value > timezone.now()
            or timezone.localdate(value) < self.instance.profile.birth_date
        ):
            raise forms.ValidationError(
                "Use um horário entre o nascimento e o momento atual."
            )
        return value


class ReminderForm(SimulationForm):
    class Meta:
        model = HydrationReminder
        fields = ["enabled", "local_time"]
        widgets = {
            "local_time": forms.TimeInput(format="%H:%M", attrs={"type": "time"})
        }


class GoalForm(VersionedGoalForm):
    target = forms.DecimalField(
        label="Meta diária pessoal (mL)",
        max_digits=12,
        decimal_places=3,
        min_value=Decimal("0.001"),
        required=False,
    )
    field_order = ["target", "deactivate", "reason", "synthetic"]
