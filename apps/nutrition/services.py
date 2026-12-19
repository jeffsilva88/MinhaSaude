from hashlib import sha256
from zoneinfo import ZoneInfo

from django.conf import settings
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.http import Http404
from django.shortcuts import get_object_or_404
from django.utils import timezone

from apps.accounts.models import CustomUser, HealthProfile
from apps.audit import services as audit

from . import models as m
from . import selectors
from .calculations import snapshot
from .forms import FORMS, Items

TITLES = {
    "food": "Cadastrar alimento",
    "portion": "Cadastrar porção",
    "meal": "Registrar refeição",
    "recipe": "Criar receita",
    "plan": "Criar plano",
    "goal": "Meta pessoal não terapêutica",
    "allergy": "Registrar alergia",
    "preference": "Registrar preferência",
    "restriction": "Registrar restrição",
}


def describe(obj) -> dict:
    data = {
        str(f.verbose_name): getattr(obj, f.attname)
        for f in obj._meta.fields
        if f.name
        not in {"created_at", "updated_at", "owner", "profile", "private_photo", "id"}
    }
    if isinstance(obj, m.MealRecord):
        data["Foto"] = (
            sha256(bytes(obj.private_photo)).hexdigest() if obj.private_photo else None
        )
        data["Itens"] = [
            {
                "alimento": item.food_id,
                "quantidade": item.quantity,
                "unidade": item.unit,
                "versão": item.source_version,
            }
            for item in selectors.current_items(obj)
        ]
    return data


def _save_items(obj, kind, items):
    for row in items:
        if not row or row.get("DELETE"):
            continue
        fields = dict(food=row["food"], quantity=row["quantity"], unit=row["unit"])
        if kind == "meal":
            food = row["food"]
            obj.items.create(
                **fields,
                revision=obj.revision,
                base_quantity=row["base"],
                nutrient_snapshot=snapshot(food, row["base"]),
                source_version=food.source_version,
            )
        elif kind == "recipe":
            obj.items.create(**fields)
        else:
            obj.items.create(**fields, recipe=row.get("recipe"))


@transaction.atomic
def edit(
    actor: CustomUser,
    kind: str,
    pk: int | None = None,
    action: str = "new",
    data=None,
    files=None,
):
    selectors.check(actor)
    if (
        kind not in FORMS
        or (kind == "portion") != (action == "portion")
        or (action in ("correct", "copy", "cook") and kind != "meal")
    ):
        raise Http404
    profile = get_object_or_404(HealthProfile.objects.select_for_update(), user=actor)
    model = FORMS[kind]._meta.model
    obj = (
        model(owner=profile)
        if kind in ("food", "recipe")
        else model(profile=profile)
        if kind != "portion"
        else None
    )
    initial = []
    before = {}
    if action == "portion":
        food = get_object_or_404(m.Food, pk=pk, owner=profile)
        obj = model(food=food, base_unit=food.base_unit)
    if action in ("copy", "correct"):
        original = get_object_or_404(m.MealRecord, profile=profile, pk=pk)
        initial = list(
            selectors.current_items(original).values("food", "quantity", "unit")
        )
        if action == "correct":
            obj = original
            before = describe(obj)
        else:
            obj.meal_type = original.meal_type
    if action == "cook":
        recipe = get_object_or_404(m.Recipe, pk=pk, owner=profile)
        initial = list(recipe.items.values("food", "quantity", "unit"))
    with timezone.override(ZoneInfo(profile.timezone)):
        form = FORMS[kind](data, files, instance=obj)
        items = None
        if kind in ("meal", "recipe", "plan"):
            items = Items(
                data,
                prefix="items",
                initial=initial,
                form_kwargs={"profile": profile, "plan": kind == "plan"},
            )
        if (
            data is None
            or not form.is_valid()
            or (items is not None and not items.is_valid())
        ):
            return form, items, False
        obj = form.save(commit=False)
        if kind == "meal":
            if before:
                obj.revision += 1
            if form.cleaned_data["photo"]:
                obj.private_photo = form.cleaned_data["photo"]
        if kind == "goal":
            obj.unit = obj.nutrient.unit
        obj.save()
        if kind == "food":
            m.FoodNutrient.objects.bulk_create(
                [
                    m.FoodNutrient(
                        food=obj,
                        nutrient=n,
                        amount_per_100=form.cleaned_data["n_" + n.code],
                    )
                    for n in form.nutrients
                ]
            )
        if items is not None:
            _save_items(obj, kind, items.cleaned_data)
        audit.record(
            actor,
            profile,
            obj._meta.model_name,
            obj.pk,
            "correct" if before else "create",
            before,
            describe(obj),
            form.cleaned_data.get("reason", TITLES[kind]),
        )
        return form, items, True


@transaction.atomic
def food_action(actor: CustomUser, pk: int, action: str) -> None:
    selectors.check(actor)
    profile = HealthProfile.objects.select_for_update().get(user=actor)
    food = get_object_or_404(selectors.foods(profile), pk=pk)
    if action == "favorite":
        previous = food.favorites.filter(pk=profile.pk).exists()
        if previous:
            food.favorites.remove(profile)
        else:
            food.favorites.add(profile)
        before, after = {"Favorito": previous}, {"Favorito": not previous}
    elif (
        action == "submit"
        and food.owner_id == profile.pk
        and food.moderation_status == "private"
    ):
        before = {"Estado": "private"}
        food.moderation_status = "pending"
        food.save(update_fields=["moderation_status", "updated_at"])
        after = {"Estado": "pending"}
    else:
        raise Http404
    audit.record(
        actor,
        profile,
        "food",
        food.pk,
        action,
        before,
        after,
        "Preferência de catálogo",
    )


@transaction.atomic
def moderate(pk: int, approve: bool) -> None:
    if not settings.NUTRITION_SIMULATION:
        raise PermissionDenied
    food = get_object_or_404(
        m.Food.objects.select_for_update(), pk=pk, moderation_status="pending"
    )
    if approve:
        public = m.Food.objects.create(
            owner=None,
            category=food.category,
            name=food.name,
            preparation=food.preparation,
            source=food.source,
            source_version=food.source_version,
            base_unit=food.base_unit,
            density=food.density,
            moderation_status="published",
        )
        for value in food.values.all():
            public.values.create(
                nutrient=value.nutrient, amount_per_100=value.amount_per_100
            )
        for portion in food.portions.all():
            public.portions.create(
                label=portion.label,
                base_quantity=portion.base_quantity,
                base_unit=portion.base_unit,
            )
    food.moderation_status = "approved" if approve else "rejected"
    food.save(update_fields=["moderation_status", "updated_at"])
