from django.contrib import messages
from django.shortcuts import redirect, render
from django.views.decorators.debug import sensitive_post_parameters
from django.views.decorators.http import require_GET, require_http_methods

from apps.accounts.decorators import personal

from . import selectors, services


@personal
@require_GET
def overview(request, profile):
    period = request.GET.get("period", "week")
    if period not in ("day", "week", "month"):
        period = "week"
    context = selectors.overview(request.user, period, request.GET.get("page"))
    return render(
        request,
        "blood_pressure/overview.html",
        {"title": "Pressão arterial", **context},
    )


@sensitive_post_parameters()
@personal
@require_http_methods(["GET", "POST"])
def edit(request, profile, pk=None, setup=False):
    form = services.entry(
        request.user,
        pk,
        setup=setup,
        data=request.POST if request.method == "POST" else None,
    )
    if form.is_valid():
        if not setup and form.instance.needs_review:
            messages.warning(
                request, "Leitura salva. Confira a ordem e os valores de PAS e PAD."
            )
        else:
            messages.success(request, "Simulação salva.")
        return redirect("pressure")
    title = (
        "Perfil de pressão arterial"
        if setup
        else "Corrigir pressão arterial"
        if pk
        else "Registrar pressão arterial"
    )
    return render(
        request,
        "blood_pressure/edit.html",
        dict(
            title=title, form=form, setup=setup, zone=profile.timezone, kind="pressure"
        ),
    )
