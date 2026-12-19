from django import forms
from django.conf import settings
from django.utils import timezone

from core.forms import SimulationForm

from .models import Condition, GlucoseHealthProfile, GlucoseRecord, Symptom


class ProfileForm(SimulationForm):
    class Meta:
        model = GlucoseHealthProfile
        fields = ["diagnosis_date", "uses_insulin", "clinical_context"]
        widgets = {
            "diagnosis_date": forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"})
        }

    def clean_diagnosis_date(self):
        day = self.cleaned_data["diagnosis_date"]
        if day and not self.instance.profile.birth_date <= day <= timezone.localdate():
            raise forms.ValidationError("Informe uma data entre o nascimento e hoje.")
        return day


class RecordForm(SimulationForm):
    class Meta:
        model = GlucoseRecord
        fields = [
            "measured_at",
            "glucose_value",
            "condition",
            "fasting_hours",
            "source",
            "meal",
            "symptoms",
        ]
        widgets = {
            "measured_at": forms.DateTimeInput(
                format="%Y-%m-%dT%H:%M:%S", attrs={"type": "datetime-local", "step": 1}
            )
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if not self.instance.pk:
            self.initial["measured_at"] = timezone.now().replace(microsecond=0)
        from apps.nutrition.selectors import meals

        self.fields["meal"].queryset = meals(self.instance.profile).none()
        if settings.NUTRITION_SIMULATION:
            self.fields["meal"].queryset = meals(self.instance.profile)
        else:
            self.fields["condition"].choices = [("", "Selecione")] + [
                (k, v) for k, v in Condition.choices if k != Condition.AFTER
            ]
            del self.fields["meal"]
        if settings.GLUCOSE_SYMPTOMS:
            self.fields["symptoms"].queryset = Symptom.objects.filter(
                active=True, applicable_domains__contains=["glucose"]
            )
        else:
            del self.fields["symptoms"]

    def clean(self):
        data = super().clean()
        at = data.get("measured_at")
        now = timezone.now()
        if at:
            day = timezone.localdate(at)
            expected = (
                self.instance.measurement_date
                if self.instance.pk
                else timezone.localdate(now)
            )
            if at > now or day != expected:
                self.add_error(
                    "measured_at",
                    "Use a data original nas correções e a data de hoje nos registros novos. Horários futuros não são permitidos.",
                )
            else:
                self.instance.measurement_date = day
        if data.get("glucose_value", None) is not None and data["glucose_value"] <= 0:
            self.add_error("glucose_value", "Informe um valor positivo.")
        meal = data.get("meal")
        if data.get("condition") == Condition.AFTER:
            if not meal or not at or meal.consumed_at >= at:
                self.add_error("meal", "Selecione uma refeição anterior à medição.")
        elif meal:
            self.add_error("meal", "O vínculo exige condição pós-prandial.")
        hours = data.get("fasting_hours")
        if data.get("condition") == Condition.FASTING:
            if not hours or hours < 0:
                self.add_error("fasting_hours", "Informe a duração positiva do jejum.")
        elif hours is not None:
            self.add_error("fasting_hours", "Preencha apenas na condição de jejum.")
        if not settings.GLUCOSE_SYMPTOMS and self.data.get("symptoms"):
            raise forms.ValidationError("Catálogo de sintomas indisponível.")
        return data
