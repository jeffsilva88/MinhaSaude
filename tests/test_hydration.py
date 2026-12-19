from datetime import UTC, datetime, timedelta
from decimal import Decimal
from unittest.mock import patch

import pytest
from django.db import IntegrityError, transaction
from django.test import Client
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import CustomUser, HealthProfile
from apps.audit.models import AuditLog
from apps.goals.models import Goal
from apps.hydration.models import HydrationRecord, HydrationReminder

pytestmark = pytest.mark.django_db


def person(name):
    user = CustomUser.objects.create_user(
        name, name + "@example.invalid", full_name=name
    )
    HealthProfile.objects.create(
        user=user,
        birth_date="1990-01-01",
        height_cm=170,
        initial_weight_kg=70,
        health_goals="Teste",
        timezone="America/Manaus",
    )
    return user


@pytest.fixture
def owner(client):
    user = person("dono")
    client.force_login(user)
    return user


def data(volume="150", instant=None):
    return dict(
        volume_ml=volume,
        consumed_at=(instant or timezone.now()).replace(microsecond=0).isoformat(),
        synthetic=True,
    )


def test_local_calendar(client, owner):
    instant = datetime(2024, 3, 1, 4, 0, tzinfo=UTC)
    for volume, at in [
        ("125.25", instant),
        ("100.5", instant),
        ("50", instant - timedelta(seconds=1)),
    ]:
        assert (
            client.post(reverse("hydration-new"), data(volume, at)).status_code == 302
        )
    for period in ("day", "month"):
        ctx = client.get(
            reverse("hydration"), dict(period=period, date="2024-03-01")
        ).context
        assert ctx["total"] == ctx["average"] == Decimal("225.75")
        assert ctx["change"] == Decimal("175.75")
        assert ctx["previous"] == 50 and len(ctx["records"]) == 2
        assert ctx["today"] is None and ctx["observed"] == 1
    for period in ("week", "year"):
        ctx = client.get(
            reverse("hydration"), dict(period=period, date="2024-03-01")
        ).context
        assert ctx["total"] == Decimal("275.75") and ctx["observed"] == 2
        assert ctx["rows"][0]["volume"] is None
    assert ctx["rows"][1]["volume"] == 50 and len(ctx["rows"]) == 12


def test_missing_and_pagination(client, owner):
    ctx = client.get(reverse("hydration")).context
    assert ctx["total"] is ctx["today"] is ctx["progress"] is None
    HydrationRecord.objects.bulk_create(
        [
            HydrationRecord(
                profile=owner.health_profile, consumed_at=timezone.now(), volume_ml=10
            )
            for _ in range(26)
        ]
    )
    ctx = client.get(reverse("hydration"), {"page": 2}).context
    assert ctx["today"] == 260 and len(ctx["records"]) == 1


@pytest.mark.parametrize(
    "change",
    [
        {"volume_ml": "-1"},
        {"volume_ml": "0"},
        {"volume_ml": "1.2345"},
        {"synthetic": False},
        {"consumed_at": "2099-01-01T10:00"},
        {"consumed_at": "1989-01-01T11:00"},
    ],
)
def test_invalid(client, owner, change):
    assert client.post(reverse("hydration-new"), data() | change).context["form"].errors
    assert not HydrationRecord.objects.exists() and not AuditLog.objects.exists()


def test_correction(client, owner):
    client.post(reverse("hydration-new"), data())
    obj = HydrationRecord.objects.get()
    url = reverse("hydration-correct", args=[obj.pk])
    changes = dict(data("180"), version=obj.updated_at.isoformat())
    assert client.post(url, changes).context["form"].errors
    changes["reason"] = "Correção"
    assert client.post(url, changes).status_code == 302
    assert client.post(url, changes).context["form"].errors
    assert client.delete(url).status_code == 405
    assert client.get(reverse("hydration")).context["today"] == 180
    assert AuditLog.objects.get(operation="correct").actor == owner


def test_versions(client, owner):
    url = reverse("hydration-goal")
    assert (
        client.post(url, dict(version="none", target=0, synthetic=True))
        .context["form"]
        .errors
    )
    assert (
        client.post(url, dict(version="none", target=100, synthetic=True)).status_code
        == 302
    )
    first = Goal.objects.get()
    client.post(reverse("hydration-new"), data())
    ctx = client.get(reverse("hydration")).context
    assert ctx["progress"] == 150 and ctx["bar"] == 100
    payload = dict(version=first.pk, target=300, reason="Teste", synthetic=True)
    assert client.post(url, payload).status_code == 302
    assert client.post(url, payload).context["form"].errors
    current = Goal.objects.get(status="active")
    first.refresh_from_db()
    assert first.effective_until == current.effective_from
    assert client.get(reverse("hydration")).context["progress"] == 50
    assert (
        client.post(url, dict(payload, version=current.pk, deactivate=True)).status_code
        == 302
    )
    assert not Goal.objects.filter(status="active").exists()


def test_reminder(client, owner):
    with patch("django.utils.timezone.now") as clock:
        clock.return_value = datetime(2026, 1, 2, 3, 58, tzinfo=UTC)
        client.force_login(owner)
        url = reverse("hydration-reminder")
        status = reverse("hydration-status")
        dismiss = reverse("hydration-dismiss")
        assert (
            client.post(
                url, dict(enabled=True, local_time="23:59", synthetic=True)
            ).status_code
            == 302
        )
        assert not client.get(status).json()["due"]
        clock.return_value += timedelta(minutes=1)
        assert client.get(status).json()["due"]
        assert client.get(dismiss).status_code == 405
        assert client.post(dismiss).status_code == 302
        assert not client.get(status).json()["due"]
        clock.return_value += timedelta(minutes=1)
        assert not client.get(status).json()["due"]
        clock.return_value += timedelta(hours=23, minutes=59)
        client.force_login(owner)
        assert client.get(status).json()["due"]
        item = HydrationReminder.objects.get()
        assert (
            client.post(
                url,
                dict(
                    local_time="23:59",
                    reason="Teste",
                    version=item.updated_at.isoformat(),
                    synthetic=True,
                ),
            ).status_code
            == 302
        )
        assert not client.get(status).json()["due"]


def test_isolation(client, owner, settings):
    other = person("outro")
    client.post(reverse("hydration-new"), dict(data(), profile=other.health_profile.pk))
    record = HydrationRecord.objects.get()
    assert record.profile == owner.health_profile
    url = reverse("hydration-correct", args=[record.pk])
    client.force_login(other)
    assert client.get(url).status_code == client.post(url, data()).status_code == 404
    assert client.get(reverse("hydration")).context["today"] is None
    for role in ("admin", "professional", "user"):
        other.role = role
        other.save()
        settings.HYDRATION_SIMULATION = role != "user"
        for name in (
            "hydration",
            "hydration-new",
            "hydration-goal",
            "hydration-reminder",
            "hydration-status",
        ):
            assert client.get(reverse(name)).status_code == 403
        assert client.post(reverse("hydration-dismiss")).status_code == 403


def test_atomic_and_constraints(client, owner):
    with (
        patch("apps.audit.services.record", side_effect=RuntimeError),
        pytest.raises(RuntimeError),
    ):
        client.post(reverse("hydration-new"), data())
    assert not HydrationRecord.objects.exists()
    with pytest.raises(IntegrityError), transaction.atomic():
        HydrationRecord.objects.create(
            profile=owner.health_profile, volume_ml=0, consumed_at=timezone.now()
        )


def test_csrf():
    for name in (
        "hydration-new",
        "hydration-goal",
        "hydration-reminder",
        "hydration-dismiss",
    ):
        assert (
            Client(enforce_csrf_checks=True).post(reverse(name), {}).status_code == 403
        )


def test_retroactive_redirect(client, owner):
    response = client.post(
        reverse("hydration-new"),
        data("70", datetime(2025, 1, 1, 3, 59, tzinfo=UTC)),
        follow=True,
    )
    assert response.context["total"] == 70
    assert response.context["start"].isoformat() == "2024-12-31"


def test_goals_rollback(client, owner):
    url = reverse("hydration-goal")
    client.post(url, dict(target=100, version="none", synthetic=True))
    goal = Goal.objects.get()
    with (
        patch("apps.audit.services.record", side_effect=RuntimeError),
        pytest.raises(RuntimeError),
    ):
        client.post(
            url, dict(target=200, version=goal.pk, reason="Teste", synthetic=True)
        )
    assert Goal.objects.get().status == "active"
    assert Goal.objects.get().target == 100
