from django import forms


class VersionedGoalForm(forms.Form):
    deactivate = forms.BooleanField(label="Encerrar a meta atual", required=False)
    reason = forms.CharField(label="Motivo da alteração", max_length=500)
    synthetic = forms.BooleanField(label="Confirmo que os dados são fictícios.")
    version = forms.CharField(widget=forms.HiddenInput)

    def __init__(self, data, current):
        self.current = current
        super().__init__(
            data,
            initial={
                "target": current.target if current else None,
                "version": str(current.pk) if current else "none",
            },
        )
        if not current:
            del self.fields["reason"], self.fields["deactivate"]

    def clean(self):
        data = super().clean()
        if data.get("version") != self.initial["version"]:
            raise forms.ValidationError("A meta mudou. Recarregue a página.")
        if not data.get("deactivate"):
            if not data.get("target"):
                self.add_error("target", "Informe uma meta.")
            elif self.current and data["target"] == self.current.target:
                self.add_error("target", "A meta informada já está ativa.")
        return data
