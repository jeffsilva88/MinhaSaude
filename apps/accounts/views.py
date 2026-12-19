from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import IntegrityError, transaction
from django.shortcuts import redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.debug import sensitive_post_parameters
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from . import forms, services
from .models import CustomUser
from .selectors import active_grants

page = require_http_methods(["GET", "POST"])


def screen(request, title, form=None, status=200, **context):
    return render(
        request,
        "accounts/page.html",
        {"title": title, "form": form, **context},
        status=status,
    )


@sensitive_post_parameters()
@never_cache
@page
def register(request):
    if request.user.is_authenticated:
        return redirect("account")
    form = forms.RegistrationForm(request.POST if request.method == "POST" else None)
    if form.is_valid():
        try:
            with transaction.atomic():
                form.save()
        except IntegrityError:
            form.add_error(None, "Usuário ou e-mail indisponível.")
        else:
            messages.success(request, "Conta criada. Entre com sua senha.")
            return redirect("login")
    return screen(request, "Criar conta", form)


@sensitive_post_parameters()
@never_cache
@page
def login_view(request):
    if request.user.is_authenticated:
        return redirect("account")
    form = forms.LoginForm(request.POST if request.method == "POST" else None)
    if form.is_valid():
        identifier = CustomUser.normalize_username(
            form.cleaned_data["identifier"]
        ).lower()
        if services.limited(request, identifier):
            return screen(
                request, "Aguarde 15 minutos para tentar novamente.", status=429
            )
        user = services.sign_in(request, identifier, form.cleaned_data["password"])
        if user:
            login(request, user)
            if services.ordinary(user) and not hasattr(user, "health_profile"):
                return redirect("profile")
            return redirect("account")
        form.add_error(None, "Usuário ou senha inválidos.")
    return screen(request, "Entrar", form)


@login_required
@require_POST
def logout_view(request):
    logout(request)
    return redirect("login")


@never_cache
@login_required
@require_GET
def account(request):
    return screen(request, "Minha conta", account=True)


@sensitive_post_parameters()
@never_cache
@login_required
@page
def issue(request):
    if request.user.role != CustomUser.Role.ADMIN:
        raise PermissionDenied
    form = forms.IssueForm(request.POST if request.method == "POST" else None)
    if form.is_valid():
        code = services.issue_reset(request.user, **form.cleaned_data)
        return screen(request, "Código de recuperação", code=code)
    return screen(request, "Verificar titular e invalidar senha atual", form)


@sensitive_post_parameters()
@never_cache
@page
def reset(request):
    form = forms.ResetForm(request.POST if request.method == "POST" else None)
    if form.is_valid():
        if services.limited(request, "reset:" + form.cleaned_data["code"]):
            return screen(request, "Tente novamente em 15 minutos.", status=429)
        try:
            services.redeem(
                form.cleaned_data["code"],
                form.cleaned_data["password"],
                form.cleaned_data["recovery_key"],
            )
        except ValidationError as exc:
            form.add_error(None, exc)
        else:
            logout(request)
            messages.success(request, "Senha alterada. Entre novamente.")
            return redirect("login")
    return screen(request, "Definir nova senha", form, recovery=True)


@never_cache
@login_required
@page
def grants(request):
    if not services.ordinary(request.user):
        raise PermissionDenied
    form = None
    if settings.PROFESSIONAL_ACCESS_ENABLED:
        form = forms.GrantForm(request.POST if request.method == "POST" else None)
        if form.is_valid():
            try:
                services.grant(request.user, **form.cleaned_data)
            except IntegrityError:
                form.add_error(None, "Autorização já existente.")
            else:
                return redirect("grants")
    elif request.method == "POST":
        raise PermissionDenied
    active = active_grants(request.user)
    return screen(
        request,
        "Autorizações profissionais",
        form,
        grants=active,
        disabled=form is None,
    )


@login_required
@require_POST
def revoke(request, pk):
    services.revoke(request.user, pk)
    return redirect("grants")


@never_cache
@login_required
@page
def profile(request):
    from .profiles import ProfileForm, submit

    if not services.ordinary(request.user):
        raise PermissionDenied
    current = getattr(request.user, "health_profile", None)
    if request.method == "POST":
        form, key = submit(request.user, request.POST)
        if form.is_valid():
            if key:
                return screen(
                    request, "Guarde sua chave de recuperação", recovery_key=key
                )
            messages.success(request, "Correção registrada.")
            return redirect("profile")
    else:
        form = ProfileForm(request.user, current)
    return screen(
        request, "Corrigir perfil" if current else "Complete seu perfil", form
    )


@never_cache
@login_required
@require_GET
def history(request):
    from apps.audit.services import history

    period = request.GET.get("period", "")
    days = int(period) if period in ("7", "30", "90") else None
    return screen(
        request,
        "Histórico do perfil",
        events=history(request.user, request.GET.get("page"), days),
        days=days,
    )


@never_cache
@login_required
@page
def deletion(request):
    from .profiles import request_deletion

    if not services.ordinary(request.user):
        raise PermissionDenied
    form = forms.DeletionForm(request.POST if request.method == "POST" else None)
    if form.is_valid():
        request_deletion(request.user)
        messages.success(
            request, "Pedido pendente de verificação. Os dados foram preservados."
        )
        return redirect("account")
    return screen(request, "Solicitar exclusão", form)


@login_required
@require_GET
def dashboard_entry(request):
    if not services.ordinary(request.user):
        raise PermissionDenied
    if not hasattr(request.user, "health_profile"):
        return redirect("profile")
    return redirect("account")
