from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from decimal import Decimal
from threading import Barrier
from unittest.mock import patch
from zoneinfo import ZoneInfo

import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError, connections, transaction
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import CustomUser, HealthProfile
from apps.audit.models import AuditLog
from apps.glucose.integrations import minutes_after_meal
from apps.glucose.models import (
    GlucoseHealthProfile,
    GlucoseRecord,
    GlucoseTarget,
    Symptom,
)
from apps.glucose.selectors import coverage, statistics
from apps.glucose.services import entry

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


@pytest.fixture
def owner(client):
    actor = person("dono")
    client.force_login(actor)
    return actor


def payload(**kwargs):
    return (
        dict(
            measured_at=timezone.now().replace(microsecond=0).isoformat(),
            glucose_value="100",
            condition="random",
            source="meter",
            synthetic=True,
        )
        | kwargs
    )


def test_summary_and_correction(client, owner):
    assert client.get(reverse("glucose")).context["average"] is None
    data = payload(condition="fasting", fasting_hours="8")
    assert client.post(reverse("glucose-new"), data).status_code == 302
    record = GlucoseRecord.objects.get()
    assert record.measurement_date == timezone.localdate(
        timezone=ZoneInfo("America/Manaus")
    )
    assert client.post(reverse("glucose-new"), data).context["form"].errors
    url = reverse("glucose-correct", args=[record.pk])
    changes = dict(data, glucose_value="110", version=record.updated_at.isoformat())
    assert client.post(url, changes).context["form"].errors
    changes["reason"] = "Erro de digitação"
    yesterday = (record.measured_at - timedelta(days=1)).isoformat()
    assert client.post(url, dict(changes, measured_at=yesterday)).context["form"].errors
    assert client.post(url, changes).status_code == 302
    assert client.post(url, changes).context["form"].errors
    assert client.delete(url).status_code == 405
    assert AuditLog.objects.get(operation="correct").actor == owner
    for period in ("day", "week", "month"):
        result = client.get(reverse("glucose"), {"period": period}).context
        assert result["average"] == result["grouped"][0][1] == 110
        assert result["classified"] == 0 and result["regularity"] == 100
        assert result["rows"][-1]["value"] == 110


@pytest.mark.parametrize(
    "invalid",
    [
        {"condition": "fasting"},
        {"fasting_hours": 3},
        {"condition": "fasting", "fasting_hours": 0},
        {"glucose_value": 0},
        {"measured_at": "2001-01-01T10:00"},
        {"measured_at": "2099-01-01T10:00"},
        {"condition": "after"},
        {"synthetic": False},
        {"symptoms": [1]},
    ],
)
def test_invalid(client, owner, invalid):
    assert (
        client.post(reverse("glucose-new"), payload(**invalid)).context["form"].errors
    )
    assert not GlucoseRecord.objects.exists() and not AuditLog.objects.exists()


def test_profile_and_isolation(client, owner, settings):
    other = person("outro")
    entry(other, data=payload())
    url = reverse("glucose-correct", args=[GlucoseRecord.objects.get().pk])
    assert client.get(url).status_code == client.post(url, payload()).status_code == 404
    assert client.get(reverse("glucose")).context["count"] == 0
    assert (
        client.post(
            reverse("glucose-profile"),
            dict(
                profile=other.health_profile.pk,
                clinical_context="Simulação",
                synthetic=True,
            ),
        ).status_code
        == 302
    )
    assert GlucoseHealthProfile.objects.get().profile.user == owner
    for role in ("admin", "professional", "user"):
        owner.role = role
        owner.save()
        settings.GLUCOSE_SIMULATION = role != "user"
        for path in (
            url,
            reverse("glucose"),
            reverse("glucose-new"),
            reverse("glucose-profile"),
        ):
            assert client.get(path).status_code == 403


def test_statistics():
    assert statistics([])["cv"] is None
    records = [
        GlucoseRecord(glucose_value=Decimal(n), condition="before") for n in (80, 120)
    ]
    result = statistics(records)
    assert result["median"] == 100 and result["deviation"] == 20 and result["cv"] == 20
    assert result["grouped"][1][1] == 100


def test_target_scope(owner, settings):
    prof = person("prof")
    prof.role = "professional"
    prof.professional_verified = True
    prof.save()
    today = timezone.localdate()
    profile = owner.health_profile
    GlucoseTarget.objects.create(
        profile=profile,
        condition="random",
        lower_limit=90,
        upper_limit=110,
        professional=prof,
        reference_source="Simulação",
        effective_from=today,
    )
    readings = [
        GlucoseRecord(
            profile=profile, condition="random", measurement_date=today, glucose_value=n
        )
        for n in [89, 90, 110, 111]
    ]
    readings.append(
        GlucoseRecord(
            profile=profile,
            condition="before",
            measurement_date=today,
            glucose_value=80,
        )
    )
    assert coverage(readings)["classified"] == 0
    settings.GLUCOSE_TARGETS = True
    result = coverage(readings)
    assert result["classified"] == 4
    assert [share for _, share in result["shares"]] == [25, 50, 25]


def test_symptoms(client, owner, settings):
    settings.GLUCOSE_SYMPTOMS = True
    item = Symptom.objects.create(
        code="test", name="Sintético", applicable_domains=["glucose"]
    )
    data = payload(symptoms=[item.pk])
    assert client.post(reverse("glucose-new"), data).context["form"].errors
    item.active = True
    item.save()
    assert client.post(reverse("glucose-new"), data).status_code == 302
    assert GlucoseRecord.objects.get().symptoms.get() == item


def test_meal():
    now = timezone.now()
    assert minutes_after_meal(1, now, (1, now - timedelta(seconds=90))) == Decimal(
        "1.5"
    )
    for meal in [
        (1, now),
        (2, now - timedelta(hours=1)),
        (1, now + timedelta(seconds=1)),
    ]:
        with pytest.raises(ValidationError):
            minutes_after_meal(1, now, meal)


def test_atomic(owner):
    with (
        patch("apps.audit.services.record", side_effect=RuntimeError),
        pytest.raises(RuntimeError),
    ):
        entry(owner, data=payload())
    assert not GlucoseRecord.objects.exists()


@pytest.mark.django_db(transaction=True)
def test_concurrent():
    user = person("concorrente")
    barrier = Barrier(2)
    data = payload()

    def save(_):
        try:
            actor = CustomUser.objects.get(pk=user.pk)
            barrier.wait(timeout=10)
            return entry(actor, data=data).is_valid()
        finally:
            connections.close_all()

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(save, range(2))) == [False, True]
    assert AuditLog.objects.count() == 1
    item = GlucoseRecord.objects.get()
    item.pk = None
    with pytest.raises(IntegrityError), transaction.atomic():
        item.save(force_insert=True)


def test_midnight(client, owner):
    from datetime import UTC, datetime

    instant = datetime(2026, 8, 2, 4, 0, 0, tzinfo=UTC)
    with patch("apps.glucose.forms.timezone.now", return_value=instant):
        client.force_login(owner)
        data = payload(measured_at=(instant - timedelta(seconds=1)).isoformat())
        assert client.post(reverse("glucose-new"), data).context["form"].errors
        assert client.post(reverse("glucose-new"), payload()).status_code == 302
        assert GlucoseRecord.objects.get().measurement_date == instant.date()


def test_previous_day_correction(owner, client):
    yesterday = timezone.now() - timedelta(days=1)
    day = timezone.localdate(yesterday, timezone=ZoneInfo("America/Manaus"))
    record = GlucoseRecord.objects.create(
        profile=owner.health_profile,
        glucose_value=100,
        condition="random",
        source="meter",
        measured_at=yesterday,
        measurement_date=day,
    )
    data = payload(
        glucose_value=101,
        reason="Teste",
        version=record.updated_at.isoformat(),
        measured_at=yesterday.isoformat(),
    )
    assert (
        client.post(reverse("glucose-correct", args=[record.pk]), data).status_code
        == 302
    )
    result = client.get(reverse("glucose"), {"period": "day"}).context
    assert result["average"] is None and result["regularity"] == 0
    assert result["latest"].glucose_value == 101


def test_unauthorized_and_csrf(client, owner):
    from django.test import Client

    for name in ("glucose-profile", "glucose-new"):
        assert (
            Client(enforce_csrf_checks=True).post(reverse(name), payload()).status_code
            == 403
        )
    client.logout()
    assert client.get(reverse("glucose")).status_code == 302
