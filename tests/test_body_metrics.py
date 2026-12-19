from datetime import timedelta
from decimal import Decimal

import pytest
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import CustomUser, HealthProfile
from apps.audit.models import AuditLog
from apps.body_metrics.models import (
    BodyComposition,
    BodyMeasurement,
    WeighingSchedule,
    WeightGoal,
    WeightRecord,
)
from apps.body_metrics.selectors import evolution


@pytest.fixture
def profile(client):
    user = CustomUser.objects.create_user(
        "teste", "teste@example.invalid", full_name="Teste"
    )
    profile = HealthProfile.objects.create(
        user=user,
        height_cm=200,
        initial_weight_kg=80,
        timezone="America/Manaus",
        birth_date="1990-01-01",
        health_goals="Teste",
    )
    WeightGoal.objects.create(
        profile=profile,
        starting_weight=80,
        target_weight=70,
        type="lose",
        start_date=timezone.now().date(),
    )
    client.force_login(user)
    return profile


pytestmark = pytest.mark.django_db


def post(client, kind, **data):
    return client.post(
        reverse("metric-new", args=[kind]),
        {"measured_at": (timezone.now() - timedelta(days=1)).isoformat(), **data},
    )


def test_daily(profile, client):
    response = client.get(reverse("metrics"))
    assert response.context["current"] is None
    for value in (75, 72, 68):
        assert (
            post(
                client,
                "weight",
                weight_kg=value,
                condition="Teste",
                measured_at="2020-01-01T10:00:00",
            ).status_code
            == 302
        )
    now = timezone.now()
    for value in (75, 72, 68):
        WeightRecord.objects.create(
            profile=profile, weight_kg=value, condition="Teste", measured_at=now
        )
    page = client.get(reverse("metrics"))
    assert page.context["current"] == 68 and page.context["bmi"] == 17
    assert page.context["mean"] == 68 and page.context["observed"] == 1
    assert page.context["progress"] == 120 and page.context["bar"] == 100
    assert page.context["percent"] == -15 and len(page.context["records"]) == 6
    WeightGoal.objects.update(target_weight=80)
    assert client.get(reverse("metrics")).context["progress"] is None


def test_calendar():
    today = timezone.now().date()
    values = {
        today: Decimal(70),
        today - timedelta(days=6): Decimal(80),
        today - timedelta(days=7): Decimal(90),
    }
    rows = evolution(values, today - timedelta(days=1), today)
    assert rows[0]["weight"] is rows[0]["moving"] is None
    assert rows[1]["moving"] == 75


@pytest.mark.parametrize(
    "kind,data",
    [
        ("weight", {"weight_kg": 0, "condition": "Teste"}),
        (
            "weight",
            {"weight_kg": 70, "condition": "Teste", "measured_at": "2099-01-01T10:00"},
        ),
        ("composition", {"water_pct": 101}),
        ("composition", {"visceral_fat": 2}),
        ("measurements", {}),
        ("measurements", {"waist_cm": -1}),
        ("schedule", {"target_days_per_week": 8}),
    ],
)
def test_rejected(client, profile, kind, data):
    assert post(client, kind, **data).context["form"].errors
    assert not AuditLog.objects.exists()


def test_optional(client, profile):
    assert post(client, "measurements", arm_cm=32).status_code == 302
    assert BodyMeasurement.objects.get().waist_cm is None
    assert post(client, "composition", body_fat_pct=0).status_code == 302
    assert BodyComposition.objects.get().water_pct is None
    assert (
        post(client, "schedule", target_days_per_week=4, active=True).status_code == 302
    )
    assert WeighingSchedule.objects.get().target_days_per_week == 4


def test_correct(client, profile):
    post(client, "weight", weight_kg=75, condition="Teste")
    item = WeightRecord.objects.get()
    url = reverse("metric-correct", args=["weight", item.pk])
    payload = dict(
        weight_kg=76,
        measured_at="2020-01-01T10:00",
        condition="Teste",
        version=item.updated_at.isoformat(),
        confirm=True,
    )
    assert client.post(url, payload).context["form"].errors
    payload["reason"] = "Correção"
    assert client.post(url, payload).status_code == 302
    assert client.post(url, payload).context["form"].errors
    assert WeightRecord.objects.get().weight_kg == 76
    assert AuditLog.objects.filter(operation="correct").count() == 1
    assert client.delete(url).status_code == 405
    other = CustomUser.objects.create_user(
        "outro", "outro@example.invalid", full_name="Outro"
    )
    HealthProfile.objects.create(
        user=other,
        height_cm=180,
        initial_weight_kg=70,
        birth_date="1990-01-01",
        health_goals="Teste",
    )
    client.force_login(other)
    assert client.get(url).status_code == 404
    assert client.post(url, payload).status_code == 404
    assert client.get(reverse("metrics")).context["current"] is None
    other.role = "admin"
    other.save()
    assert client.get(reverse("metrics")).status_code == 403


def test_local_midnight_and_order(client, profile):
    from zoneinfo import ZoneInfo

    zone = ZoneInfo(profile.timezone)
    midnight = timezone.localtime(timezone.now(), zone).replace(
        hour=0, minute=0, second=0, microsecond=0
    )
    for offset, value in ((0, 72), (-1, 73), (-2, 80)):
        WeightRecord.objects.create(
            profile=profile,
            measured_at=midnight + timedelta(minutes=offset),
            weight_kg=value,
            condition="Teste",
        )
    page = client.get(reverse("metrics"), {"days": 7})
    assert page.context["observed"] == 2
    assert page.context["rows"][-1]["moving"] == Decimal("72.5")
    assert page.context["rows"][-2]["weight"] == 73
    assert page.context["current"] == 72


def test_failed_audit_rolls_back(client, profile):
    from unittest.mock import patch

    with (
        patch("apps.audit.services.record", side_effect=RuntimeError),
        pytest.raises(RuntimeError),
    ):
        post(client, "weight", weight_kg=68, condition="Teste")
    assert not WeightRecord.objects.exists()


@pytest.mark.parametrize("kind", ["weight", "schedule", "measurements", "composition"])
def test_protected_routes(client, profile, kind):
    user = profile.user
    user.role = "professional"
    user.save()
    url = reverse("metric-new", args=[kind])
    assert client.get(url).status_code == 403
    assert client.post(url, {}).status_code == 403
    client.logout()
    assert client.get(url).status_code == 302
