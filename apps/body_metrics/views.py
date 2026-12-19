from django.contrib import messages
from django.http import Http404
from django.shortcuts import redirect, render
from django.views.decorators.debug import sensitive_post_parameters
from django.views.decorators.http import require_GET, require_http_methods

from apps.accounts.decorators import personal

from . import selectors, services
from .forms import FORMS


@personal
@require_GET
def overview(request, profile):
    kind = request.GET.get("kind", "weight")
    if kind not in ("weight", "measurements", "composition"):
        raise Http404
    period = request.GET.get("days", "30")
    days = int(period) if period in ("7", "30", "90", "365") else 30
    return render(
        request,
        "body_metrics/overview.html",
        dict(
            title="Peso e medidas",
            kind=kind,
            zone=profile.timezone,
            records=selectors.records(profile, FORMS[kind], request.GET.get("page")),
            **selectors.summary(profile, days),
        ),
    )


@sensitive_post_parameters()
@personal
@require_http_methods(["GET", "POST"])
def edit(request, profile, kind, pk=None):
    if kind not in services.TITLES:
        raise Http404
    if request.method == "POST":
        form = services.submit(request.user, kind, pk, request.POST)
        if form.is_valid():
            messages.success(request, "Registro salvo.")
            return redirect(
                "metrics"
                if kind == "schedule"
                else f"/health/weight/?kind={kind}#records"
            )
    else:
        form = FORMS[kind](instance=services.entry(profile, kind, pk))
    title = ("Corrigir · " if form.instance.pk else "") + services.TITLES[kind]
    return render(
        request,
        "body_metrics/edit.html",
        dict(form=form, title=title, kind=kind, zone=profile.timezone),
    )
