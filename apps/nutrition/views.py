from django.contrib import messages
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.debug import sensitive_post_parameters
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from apps.accounts.decorators import personal

from . import models as m
from . import selectors, services


@personal
@require_GET
def overview(request, profile):
    period = request.GET.get("period", "day")
    if period not in ("day", "week", "month", "year"):
        period = "day"
    context = selectors.overview(request.user, period, request.GET.get("page"))
    return render(
        request, "nutrition/overview.html", {"title": "Alimentação", **context}
    )


@personal
@require_GET
def catalog(request, profile):
    search = request.GET.get("q", "")[:150]
    favorites = request.GET.get("favorites") == "1"
    foods = selectors.catalog(request.user, search, favorites, request.GET.get("page"))
    return render(
        request,
        "nutrition/catalog.html",
        dict(
            title="Catálogo de alimentos",
            foods=foods,
            search=search,
            favorites=favorites,
        ),
    )


@personal
@require_GET
def planning(request, profile):
    selectors.check(request.user)
    return render(
        request,
        "nutrition/planning.html",
        dict(
            title="Planejamento alimentar",
            recipes=m.Recipe.objects.filter(owner=profile).prefetch_related(
                "items__food"
            ),
            plans=m.MealPlan.objects.filter(profile=profile)
            .prefetch_related("items__food", "items__recipe")
            .order_by("-planned_at"),
            goals=m.NutritionGoal.objects.filter(profile=profile).select_related(
                "nutrient"
            ),
            notes=[
                (services.TITLES[key], key, model.objects.filter(profile=profile))
                for key, model in [
                    ("restriction", m.DietaryRestriction),
                    ("allergy", m.FoodAllergy),
                    ("preference", m.FoodPreference),
                ]
            ],
        ),
    )


@personal
@require_POST
def food_action(request, profile, pk, action):
    services.food_action(request.user, pk, action)
    return redirect("food-catalog")


@sensitive_post_parameters()
@personal
@require_http_methods(["GET", "POST"])
def edit(request, profile, kind, pk=None, action="new"):
    form, items, saved = services.edit(
        request.user,
        kind,
        pk,
        action,
        request.POST if request.method == "POST" else None,
        request.FILES if request.method == "POST" else None,
    )
    if saved:
        messages.success(request, "Registro salvo.")
        return redirect(
            "nutrition"
            if kind == "meal"
            else "food-catalog"
            if kind in ("food", "portion")
            else "planning"
        )
    title = {
        "correct": "Corrigir refeição",
        "copy": "Copiar refeição",
        "cook": "Registrar receita como refeição",
    }.get(action, services.TITLES[kind])
    return render(
        request,
        "nutrition/edit.html",
        dict(
            title=title,
            kind=kind,
            form=form,
            items=items,
            zone=profile.timezone,
            action=action,
        ),
    )


@personal
@require_GET
def photo(request, profile, pk):
    selectors.check(request.user)
    meal = get_object_or_404(m.MealRecord, profile=profile, pk=pk)
    if not meal.private_photo:
        raise Http404
    response = HttpResponse(bytes(meal.private_photo), content_type="image/jpeg")
    response["Content-Disposition"] = 'inline; filename="meal.jpg"'
    response["X-Content-Type-Options"] = "nosniff"
    return response
