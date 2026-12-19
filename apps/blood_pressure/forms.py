from django import forms
from django.utils import timezone

from apps.glucose.models import Symptom
from core.forms import SimulationForm

from .models import BloodPressureHealthProfile, BloodPressureRecord


class ProfileForm(SimulationForm):
    class Meta:
        model = BloodPressureHealthProfile
        fields = [
            "clinical_condition",
            "diagnosis_date",
            "uses_medication",
            "clinical_context",
        ]
        widgets = {
            "diagnosis_date": forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"})
        }

    def clean_diagnosis_date(self):
        value = self.cleaned_data["diagnosis_date"]
        if (
            value
            and not self.instance.profile.birth_date <= value <= timezone.localdate()
        ):
            raise forms.ValidationError("Informe uma data entre o nascimento e hoje.")
        return value


class RecordForm(SimulationForm):
    class Meta:
        model = BloodPressureRecord
        fields = [
            "measured_at",
            "period",
            "systolic",
            "diastolic",
            "heart_rate",
            "arm",
            "position",
            "condition",
            "source",
            "symptoms",
        ]
        widgets = {
            "measured_at": forms.DateTimeInput(
                format="%Y-%m-%dT%H:%M:%S", attrs={"type": "datetime-local", "step": 1}
            ),
            "symptoms": forms.CheckboxSelectMultiple(),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if not self.instance.pk:
            self.initial["measured_at"] = timezone.now().replace(microsecond=0)
        self.fields["symptoms"].queryset = Symptom.objects.filter(
            active=True, applicable_domains__contains=["blood_pressure"]
        ).order_by("name")
        for name in ("systolic", "diastolic", "heart_rate"):
            self.fields[name].widget.attrs["min"] = 1

    def clean_measured_at(self):
        at = self.cleaned_data["measured_at"]
        now = timezone.now()
        day = timezone.localdate(at)
        expected = (
            self.instance.measurement_date
            if self.instance.pk
            else timezone.localdate(now)
        )
        if at > now or day != expected:
            raise forms.ValidationError(
                "Use a data de hoje para novas leituras e preserve a data original nas correções. Horários futuros não são permitidos."
            )
        self.instance.measurement_date = day
        return at

    def clean(self):
        data = super().clean()
        for name in ("systolic", "diastolic", "heart_rate"):
            if name in data and data[name] <= 0:
                self.add_error(name, "Informe um valor positivo.")
        return data
