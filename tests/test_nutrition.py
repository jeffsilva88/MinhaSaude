from datetime import timedelta
from decimal import Decimal
from io import BytesIO
from unittest.mock import patch

import pytest
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from django.utils import timezone
from PIL import Image

from apps.accounts.models import CustomUser, HealthProfile
from apps.glucose.models import GlucoseRecord
from apps.nutrition import models as m
from apps.nutrition.calculations import convert, totals
from apps.nutrition.services import moderate

pytestmark = pytest.mark.django_db


def person(name):
    actor = CustomUser.objects.create_user(
        name, name + "@example.invalid", full_name=name
    )
    HealthProfile.objects.create(
        user=actor,
        birth_date="1990-01-01",
        height_cm=170,
        initial_weight_kg=70,
        health_goals="Teste",
        timezone="America/Manaus",
    )
    return actor


def new(kind):
    return reverse("nutrition-new", args=[kind])


@pytest.fixture
def food(client):
    actor = person("dono")
    client.force_login(actor)
    response = client.post(
        new("food"),
        dict(
            name="Teste",
            source="Simulação",
            source_version="1",
            category=m.FoodCategory.objects.first().pk,
            base_unit="g",
            n_energy="120",
            n_carbs="0",
            synthetic=True,
        ),
    )
    assert response.status_code == 302
    return m.Food.objects.get()


def meal(food, **changes):
    return {
        "synthetic": "on",
        "meal_type": "lunch",
        "consumed_at": (timezone.now() - timedelta(hours=1))
        .replace(microsecond=0)
        .isoformat(),
        "items-TOTAL_FORMS": 1,
        "items-INITIAL_FORMS": 0,
        "items-0-food": food.pk,
        "items-0-unit": "g",
        "items-0-quantity": "50",
        **changes,
    }


def test_conversion(client, food):
    with pytest.raises(ValidationError):
        convert(food, Decimal("5"), "ml")
    food.density = Decimal("1.25")
    assert convert(food, Decimal("10"), "ml") == Decimal("12.5")
    food.base_unit = "ml"
    assert convert(food, Decimal("10"), "g") == 8
    food.refresh_from_db()
    with pytest.raises(ValidationError):
        convert(food, Decimal("2"), "colher")
    assert (
        client.post(
            reverse("portion-new", args=[food.pk]),
            dict(label="Colher", base_quantity=15, synthetic=True),
        ).status_code
        == 302
    )
    assert convert(food, Decimal("2"), "colher") == 30


def test_snapshots(client, food):
    assert client.post(new("meal"), meal(food)).status_code == 302
    original = m.MealItem.objects.get()
    food.values.update(amount_per_100=200)
    response = client.get(reverse("nutrition"))
    result = {row["code"]: row for row in response.context["totals"]}
    assert result["energy"]["amount"] == 60
    assert result["protein"]["amount"] is None
    assert result["carbs"]["amount"] == 0
    obj = original.meal
    url = reverse("meal-correct", args=[obj.pk])
    data = meal(
        food,
        reason="Teste",
        version=obj.updated_at.isoformat(),
        **{"items-0-quantity": 25, "items-INITIAL_FORMS": 1},
    )
    assert client.post(url, data).status_code == 302
    assert client.post(url, data).context["form"].errors
    assert m.MealItem.objects.count() == 2
    assert client.get(reverse("nutrition")).context["totals"][0]["amount"] == 50
    assert (
        client.post(reverse("meal-copy", args=[obj.pk]), meal(food)).status_code == 302
    )
    assert m.MealRecord.objects.count() == 2
    assert client.delete(url).status_code == 405


def test_partial(client, food):
    other = m.Food.objects.create(
        owner=food.owner,
        category=food.category,
        base_unit="g",
        name="Outro",
        source="Teste",
        source_version="1",
    )
    data = meal(
        food,
        **{
            "items-TOTAL_FORMS": 2,
            "items-1-food": other.pk,
            "items-1-unit": "g",
            "items-1-quantity": 10,
        },
    )
    assert client.post(new("meal"), data).status_code == 302
    assert client.get(reverse("nutrition")).context["totals"][0]["partial"]
    assert (
        len(
            totals(
                [
                    {"nutrients": {"x": {"unit": u, "name": "X", "value": "2"}}}
                    for u in ("g", "mg")
                ]
            )
        )
        == 2
    )


def test_photo(client, food):
    bad = SimpleUploadedFile("bad.png", b"<html>", "image/png")
    assert client.post(new("meal"), meal(food, photo=bad)).context["form"].errors
    data = BytesIO()
    Image.new("RGB", (4, 4)).save(data, "PNG")
    upload = SimpleUploadedFile("x.png", data.getvalue(), "image/png")
    assert client.post(new("meal"), meal(food, photo=upload)).status_code == 302
    obj = m.MealRecord.objects.get()
    url = reverse("meal-photo", args=[obj.pk])
    response = client.get(url)
    assert (
        response["Content-Type"] == "image/jpeg"
        and "no-store" in response["Cache-Control"]
    )
    client.force_login(person("outro"))
    assert client.get(url).status_code == 404
    assert client.get(reverse("meal-correct", args=[obj.pk])).status_code == 404
    assert client.get(reverse("meal-copy", args=[obj.pk])).status_code == 404
    assert client.post(new("meal"), meal(food)).context["items"].errors
    assert not client.get(reverse("food-catalog")).context["foods"]


def test_glucose(client, food):
    now = timezone.now().replace(microsecond=0)
    assert (
        client.post(
            new("meal"),
            meal(food, consumed_at=(now - timedelta(minutes=90)).isoformat()),
        ).status_code
        == 302
    )
    obj = m.MealRecord.objects.get()
    data = dict(
        synthetic=True,
        condition="after",
        glucose_value=100,
        source="meter",
        measured_at=now.isoformat(),
        meal=obj.pk,
    )
    assert client.post(reverse("glucose-new"), data).status_code == 302
    assert GlucoseRecord.objects.get().post_meal_minutes == 90
    assert "90 min" in client.get(reverse("glucose")).content.decode()
    url = reverse("meal-correct", args=[obj.pk])
    assert (
        client.post(
            url,
            meal(
                food,
                reason="Teste",
                version=obj.updated_at.isoformat(),
                consumed_at=now.isoformat(),
            ),
        )
        .context["form"]
        .errors
    )
    client.force_login(person("outro"))
    assert client.post(reverse("glucose-new"), data).context["form"].errors


def test_planning(client, food):
    assert (
        client.post(
            new("recipe"),
            meal(food, name="Teste", yield_quantity=2, yield_unit="porções"),
        ).status_code
        == 302
    )
    recipe = m.Recipe.objects.get()
    assert client.get(reverse("recipe-cook", args=[recipe.pk])).status_code == 200
    for period in ("day", "week", "month"):
        assert (
            client.post(
                new("plan"), meal(food, period=period, planned_at="2026-12-10")
            ).status_code
            == 302
        )
    assert (
        client.post(
            new("plan"),
            meal(
                food,
                period="day",
                planned_at="2026-12-10",
                **{
                    "items-0-food": "",
                    "items-0-recipe": recipe.pk,
                    "items-0-unit": "porções",
                },
            ),
        ).status_code
        == 302
    )
    for kind in ("allergy", "restriction", "preference"):
        assert (
            client.post(
                new(kind), dict(synthetic=True, description="Exemplo")
            ).status_code
            == 302
        )
    goal = dict(
        synthetic=True,
        nutrient=m.Nutrient.objects.first().pk,
        lower=1,
        upper=2,
        effective_from="2026-01-01",
    )
    assert client.post(new("goal"), goal).status_code == 302
    assert client.post(new("goal"), goal).context["form"].errors
    assert client.get(reverse("planning")).status_code == 200
    assert not m.MealRecord.objects.exists()


def test_moderation(client, food):
    for action in ("favorite", "submit"):
        assert (
            client.post(reverse("food-action", args=[food.pk, action])).status_code
            == 302
        )
    assert client.get(reverse("food-catalog"), {"favorites": "1"}).context["foods"]
    client.force_login(person("outro"))
    assert not client.get(reverse("food-catalog")).context["foods"]
    moderate(food.pk, True)
    assert client.get(reverse("food-catalog")).context["foods"][0].owner is None


def test_rollback(client, food):
    with (
        patch("apps.audit.services.record", side_effect=RuntimeError),
        pytest.raises(RuntimeError),
    ):
        client.post(new("meal"), meal(food))
    assert not m.MealItem.objects.exists() and not m.MealRecord.objects.exists()


def test_roles(client, food, settings):
    actor = food.owner.user
    for role in ("admin", "professional", "user"):
        actor.role = role
        actor.save()
        settings.NUTRITION_SIMULATION = role != "user"
        for url in (
            new("meal"),
            new("food"),
            reverse("planning"),
            reverse("food-catalog"),
            reverse("nutrition"),
        ):
            assert client.get(url).status_code == 403


def test_unbound_get_and_copy_initial(client, food):
    response = client.get(new("meal"))
    assert not response.context["form"].is_bound
    assert response.context["form"]["consumed_at"].value()
    assert client.post(new("meal"), meal(food)).status_code == 302
    obj = m.MealRecord.objects.get()
    for name in ["meal-copy", "meal-correct"]:
        response = client.get(reverse(name, args=[obj.pk]))
        assert not response.context["form"].is_bound
        assert response.context["form"]["meal_type"].value() == "lunch"
        assert response.context["items"][0]["food"].value() == food.pk


def test_no_density_and_future(client, food):
    assert (
        client.post(new("meal"), meal(food, **{"items-0-unit": "ml"}))
        .context["items"]
        .errors
    )
    assert (
        client.post(new("meal"), meal(food, consumed_at="2099-01-01T10:00"))
        .context["form"]
        .errors
    )
    assert not m.MealRecord.objects.exists()


def test_invalid_portion_and_goals(client, food):
    assert (
        client.post(
            reverse("portion-new", args=[food.pk]),
            dict(label="Teste", base_quantity=0, synthetic=True),
        )
        .context["form"]
        .errors
    )
    goal = dict(
        synthetic=True,
        nutrient=m.Nutrient.objects.first().pk,
        lower=3,
        upper=1,
        effective_from="2026-01-01",
    )
    assert client.post(new("goal"), goal).context["form"].errors
    assert not m.NutritionGoal.objects.exists()


def test_private_food_stays_private(client, food):
    other = person("outro")
    client.force_login(other)
    assert (
        client.post(reverse("food-action", args=[food.pk, "favorite"])).status_code
        == 404
    )
    assert (
        client.post(reverse("food-action", args=[food.pk, "submit"])).status_code == 404
    )
    assert client.get(reverse("portion-new", args=[food.pk])).status_code == 404
    assert not other.health_profile.favorite_foods.exists()
