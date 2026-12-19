from django.contrib import messages
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.debug import sensitive_post_parameters
from django.views.decorators.http import require_GET, require_http_methods

from apps.accounts.decorators import personal

from . import selectors, services


@personal
@require_GET
def overview(request, profile):
    period = request.GET.get("period", "week")
    if period not in selectors.PERIODS:
        period = "week"
    context = selectors.overview(
        request.user, period, request.GET.get("date", ""), request.GET.get("page")
    )
    return render(
        request,
        "physical_activity/overview.html",
        {"title": "Atividade física", **context},
    )


@sensitive_post_parameters()
@personal
@require_http_methods(["GET", "POST"])
def edit(request, profile, kind="record", pk=None):
    form = services.entry(
        request.user, kind, pk, request.POST if request.method == "POST" else None
    )
    if form.is_valid():
        messages.success(request, "Alterações salvas.")
        if kind == "record":
            day = timezone.localdate(form.instance.consumed_at)
            if day != timezone.localdate():
                return redirect(
                    reverse(
                        "activities", query={"period": "day", "date": day.isoformat()}
                    )
                )
        return redirect("activities")
    title = {
        "record": "Corrigir atividade" if pk else "Registrar atividade",
        "duration": "Meta semanal de duração",
        "frequency": "Meta semanal de frequência",
    }[kind]
    return render(
        request,
        "physical_activity/edit.html",
        dict(title=title, form=form, zone=profile.timezone, kind=kind),
    )
