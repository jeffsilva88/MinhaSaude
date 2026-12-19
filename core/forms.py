from django import forms


class SimulationForm(forms.ModelForm):
    synthetic = forms.BooleanField(label="Confirmo que os dados são fictícios.")
    reason = forms.CharField(label="Motivo da correção", max_length=500)
    version = forms.CharField(widget=forms.HiddenInput)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk:
            self.initial["version"] = self.instance.updated_at.isoformat()
        else:
            del self.fields["reason"], self.fields["version"]

    def clean(self):
        data = super().clean()
        if (
            self.instance.pk
            and data.get("version") != self.instance.updated_at.isoformat()
        ):
            raise forms.ValidationError("Registro alterado. Recarregue a página.")
        return data
