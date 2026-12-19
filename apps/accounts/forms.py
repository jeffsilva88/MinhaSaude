from django import forms
from django.conf import settings
from django.contrib.auth.forms import BaseUserCreationForm

from .models import CustomUser


class RegistrationForm(BaseUserCreationForm):
    class Meta:
        model = CustomUser
        fields = ("username", "email", "full_name")

    def clean_username(self):
        name = self.cleaned_data["username"].lower()
        if "@" in name:
            raise forms.ValidationError("Use um nome de usuário sem @.")
        return name

    def clean_email(self):
        return self.cleaned_data["email"].lower()


class LoginForm(forms.Form):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["identifier"].widget.attrs.update(
            placeholder="Digite seu usuário ou e-mail", autocomplete="username"
        )
        self.fields["password"].widget.attrs.update(
            placeholder="Digite sua senha", autocomplete="current-password"
        )

    identifier = forms.CharField(label="Usuário ou e-mail", max_length=254)
    password = forms.CharField(label="Senha", strip=False, widget=forms.PasswordInput)


class IssueForm(forms.Form):
    username = forms.CharField(label="Usuário", max_length=150)
    verified = forms.BooleanField(
        label="Confirmei a identidade do titular fora do sistema."
    )


class ResetForm(forms.Form):
    recovery_key = forms.CharField(
        label="Chave de recuperação (obrigatória se já houver perfil)",
        required=False,
        widget=forms.PasswordInput,
        max_length=100,
    )
    code = forms.CharField(
        label="Código temporário", widget=forms.PasswordInput, max_length=100
    )
    password = forms.CharField(
        label="Nova senha", strip=False, widget=forms.PasswordInput
    )
    confirmation = forms.CharField(
        label="Repita a senha", strip=False, widget=forms.PasswordInput
    )

    def clean(self):
        data = super().clean()
        if data.get("password") != data.get("confirmation"):
            raise forms.ValidationError("As senhas não coincidem.")
        return data


class GrantForm(forms.Form):
    username = forms.CharField(label="Usuário profissional", max_length=150)
    scope = forms.ChoiceField(
        label="Permissão",
        choices=lambda: [(s, s) for s in settings.PROFESSIONAL_SCOPES],
    )
    days = forms.IntegerField(label="Validade em dias", min_value=1, max_value=365)


class DeletionForm(forms.Form):
    confirm = forms.BooleanField(
        label="Solicito a exclusão da minha conta e entendo que o pedido passará por verificação."
    )
