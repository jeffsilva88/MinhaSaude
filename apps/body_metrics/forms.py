from django import forms
from django.utils import timezone

from .models import (
    COMPOSITION,
    LENGTHS,
    BodyComposition,
    BodyMeasurement,
    WeighingSchedule,
    WeightRecord,
)


class EntryForm(forms.ModelForm):
    reason = forms.CharField(label="Motivo da correção", max_length=500)
    confirm = forms.BooleanField(label="Confirmo a correção")
    version = forms.CharField(widget=forms.HiddenInput)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk:
            self.initial["version"] = self.instance.updated_at.isoformat()
        else:
            for name in ("confirm", "reason", "version"):
                del self.fields[name]
        if "measured_at" in self.fields:
            field = self.fields["measured_at"]
            field.widget = forms.DateTimeInput(
                format="%Y-%m-%dT%H:%M:%S",
                attrs={"type": "datetime-local", "step": "1"},
            )
            if not self.instance.pk:
                self.initial["measured_at"] = timezone.now().replace(microsecond=0)
        for name, field in self.fields.items():
            if isinstance(field, forms.DecimalField):
                field.min_value = 0 if name.endswith("_pct") else 0.001
                field.widget.attrs["min"] = field.min_value
                if name.endswith("_pct"):
                    field.widget.attrs["max"] = 100

    def clean_measured_at(self):
        value = self.cleaned_data["measured_at"]
        if value > timezone.now():
            raise forms.ValidationError("Informe um horário que já passou.")
        if timezone.localtime(value).date() < self.instance.profile.birth_date:
            raise forms.ValidationError("A data é anterior ao nascimento.")
        return value

    def clean(self):
        values = super().clean()
        for key, value in list(values.items()):
            if isinstance(self.fields[key], forms.DecimalField) and value is not None:
                if key.endswith("_pct") and not 0 <= value <= 100:
                    self.add_error(key, "Informe um percentual de 0 a 100.")
                elif not key.endswith("_pct") and value <= 0:
                    self.add_error(key, "Informe um valor positivo.")
        if (
            values.get("target_days_per_week") is not None
            and not 1 <= values["target_days_per_week"] <= 7
        ):
            self.add_error("target_days_per_week", "Escolha de 1 a 7 dias.")
        if (
            self.instance.pk
            and values.get("version") != self.instance.updated_at.isoformat()
        ):
            raise forms.ValidationError("Registro alterado. Recarregue a página.")
        if (
            not self.errors
            and "measured_at" in self.fields
            and not any(
                isinstance(f, forms.DecimalField) and values.get(n) is not None
                for n, f in self.fields.items()
            )
        ):
            raise forms.ValidationError("Informe pelo menos uma medida.")
        return values


class WeightForm(EntryForm):
    class Meta:
        model = WeightRecord
        fields = ["measured_at", "weight_kg", "condition"]


class MeasurementForm(EntryForm):
    class Meta:
        model = BodyMeasurement
        fields = ["measured_at", *LENGTHS]


class CompositionForm(EntryForm):
    class Meta:
        model = BodyComposition
        fields = ["measured_at", *COMPOSITION, "method", "device"]


class ScheduleForm(EntryForm):
    class Meta:
        model = WeighingSchedule
        fields = ["target_days_per_week", "active"]


FORMS = {
    "weight": WeightForm,
    "measurements": MeasurementForm,
    "composition": CompositionForm,
    "schedule": ScheduleForm,
}
