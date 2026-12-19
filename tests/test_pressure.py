from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from threading import Barrier
from unittest.mock import patch
from zoneinfo import ZoneInfo

import pytest
from django.db import IntegrityError, connections, transaction
from django.test import Client
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import CustomUser, HealthProfile
from apps.audit.models import AuditLog
from apps.blood_pressure.models import (
    BloodPressureHealthProfile,
    BloodPressureRecord,
    BloodPressureTarget,
)
from apps.blood_pressure.selectors import statistics
from apps.blood_pressure.services import entry
from apps.body_metrics.models import WeightRecord
from apps.glucose.models import Symptom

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
            period="morning",
            systolic=110,
            diastolic=80,
            heart_rate=70,
            condition="rest",
            arm="left",
            position="sitting",
            source="digital",
            synthetic=True,
        )
        | kwargs
    )


def test_two_periods(client, owner, settings):
    assert client.get(reverse("pressure")).context["latest"] is None
    now = timezone.now().replace(microsecond=0)
    morning = payload(measured_at=now.isoformat())
    night = dict(morning, period="night", systolic=130, heart_rate=90)
    for data in (morning, night):
        assert client.post(reverse("pressure-new"), data).status_code == 302
    assert client.post(reverse("pressure-new"), night).context["form"].errors
    WeightRecord.objects.create(
        profile=owner.health_profile, weight_kg=67, condition="Teste", measured_at=now
    )
    for period in ["day", "week", "month"]:
        ctx = client.get(reverse("pressure"), {"period": period}).context
        assert ctx["count"] == 2 and ctx["daily_count"] == 1
        assert ctx["latest"].period == "night"
        assert ctx["rows"][-1]["weight"] == 67
        assert ctx["indicators"][0][1]["average"] == 120
        assert ctx["indicators"][0][2] == 130
        assert ctx["indicators"][2][1]["average"] == 80
        assert ctx["classified"] == 0
    prof = person("prof")
    prof.role = "professional"
    prof.professional_verified = True
    prof.save()
    BloodPressureTarget.objects.create(
        profile=owner.health_profile,
        context="rest",
        systolic_min=120,
        systolic_max=140,
        diastolic_min=70,
        diastolic_max=90,
        professional=prof,
        reference_source="Simulação",
        effective_from=ctx["latest"].measurement_date,
    )
    assert client.get(reverse("pressure")).context["classified"] == 0
    settings.PRESSURE_TARGETS = True
    ctx = client.get(reverse("pressure")).context
    assert (
        ctx["classified"] == 2
        and ctx["shares"]["Mista"] == 50
        and ctx["shares"]["Dentro"] == 50
    )


def test_math():
    a = BloodPressureRecord(systolic=110, diastolic=80)
    b = BloodPressureRecord(systolic=90, diastolic=80)
    assert a.pulse_pressure == 30 and a.estimated_mean == Decimal("90")
    result = statistics([a, b], "systolic")
    assert result["median"] == 100 and result["deviation"] == result["cv"] == 10
    assert statistics([], "heart_rate")["cv"] is None


@pytest.mark.parametrize(
    "invalid",
    [
        {"heart_rate": ""},
        {"heart_rate": 0},
        {"systolic": 0},
        {"diastolic": -1},
        {"period": "other"},
        {"condition": "casual"},
        {"arm": ""},
        {"source": ""},
        {"position": ""},
        {"measured_at": "2001-01-01T10:00"},
        {"measured_at": "2099-01-01T10:00"},
        {"synthetic": False},
    ],
)
def test_invalid(client, owner, invalid):
    assert (
        client.post(reverse("pressure-new"), payload(**invalid)).context["form"].errors
    )
    assert not BloodPressureRecord.objects.exists() and not AuditLog.objects.exists()


def test_correction(client, owner):
    item = Symptom.objects.get(code="bp_headache")
    data = payload(symptoms=[item.pk], systolic=75)
    response = client.post(reverse("pressure-new"), data, follow=True)
    assert "Confira a ordem" in response.content.decode()
    original = BloodPressureRecord.objects.get()
    assert original.needs_review and original.symptoms.get() == item
    url = reverse("pressure-correct", args=[original.pk])
    changes = dict(data, systolic=120, version=original.updated_at.isoformat())
    assert client.post(url, changes).context["form"].errors
    changes["reason"] = "Teste"
    assert (
        client.post(url, dict(changes, measured_at="2020-01-01T10:00"))
        .context["form"]
        .errors
    )
    assert client.post(url, changes).status_code == 302
    assert client.post(url, changes).context["form"].errors
    assert client.delete(url).status_code == 405
    assert BloodPressureRecord.objects.get().systolic == 120
    assert AuditLog.objects.get(operation="correct").actor == owner


def test_isolation(client, owner, settings):
    other = person("outro")
    entry(other, None, False, payload())
    url = reverse("pressure-correct", args=[BloodPressureRecord.objects.get().pk])
    assert client.get(url).status_code == client.post(url, payload()).status_code == 404
    assert client.get(reverse("pressure")).context["count"] == 0
    assert (
        client.post(
            reverse("pressure-profile"),
            dict(
                profile=other.health_profile.pk,
                clinical_context="Simulação",
                synthetic=True,
            ),
        ).status_code
        == 302
    )
    assert BloodPressureHealthProfile.objects.get().profile.user == owner
    for role in ("admin", "professional", "user"):
        owner.role = role
        owner.save()
        settings.PRESSURE_SIMULATION = role != "user"
        for path in (
            url,
            reverse("pressure"),
            reverse("pressure-new"),
            reverse("pressure-profile"),
        ):
            assert client.get(path).status_code == 403


def test_midnight(client, owner):
    now = datetime(2026, 8, 5, 4, 0, 0, tzinfo=UTC)
    with patch("apps.blood_pressure.forms.timezone.now", return_value=now):
        client.force_login(owner)
        old = now - timedelta(seconds=1)
        assert (
            client.post(reverse("pressure-new"), payload(measured_at=old.isoformat()))
            .context["form"]
            .errors
        )
        assert client.post(reverse("pressure-new"), payload()).status_code == 302
        data = payload(measured_at=old, systolic=100)
        del data["synthetic"]
        BloodPressureRecord.objects.create(
            profile=owner.health_profile,
            measurement_date=timezone.localdate(
                old, timezone=ZoneInfo("America/Manaus")
            ),
            **data,
        )
        ctx = client.get(reverse("pressure")).context
        assert ctx["regularity"] == 50 and ctx["trends"][0][1] == 10


def test_atomic(owner):
    with (
        patch("apps.audit.services.record", side_effect=RuntimeError),
        pytest.raises(RuntimeError),
    ):
        entry(owner, None, False, payload())
    assert not BloodPressureRecord.objects.exists()


def test_csrf():
    assert (
        Client(enforce_csrf_checks=True)
        .post(reverse("pressure-new"), payload())
        .status_code
        == 403
    )


@pytest.mark.django_db(transaction=True)
def test_concurrent():
    user = person("concorrente")
    barrier = Barrier(2)
    data = payload()

    def save(_):
        try:
            actor = CustomUser.objects.get(pk=user.pk)
            barrier.wait(timeout=10)
            return entry(actor, None, False, data).is_valid()
        finally:
            connections.close_all()

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(save, range(2))) == [False, True]
    assert AuditLog.objects.count() == 1
    item = BloodPressureRecord.objects.get()
    item.pk = None
    with pytest.raises(IntegrityError), transaction.atomic():
        item.save(force_insert=True)


def test_alert_inputs_preserve_morning(owner):
    from apps.blood_pressure.selectors import alert_candidates

    symptom = Symptom.objects.get(code="bp_dizziness")
    morning = entry(owner, None, False, payload(symptoms=[symptom.pk])).instance
    night = entry(owner, None, False, payload(period="night")).instance
    other = person("outro")
    entry(other, None, False, payload())
    candidates = alert_candidates(owner, morning.measurement_date)
    assert [item.pk for item in candidates] == [morning.pk, night.pk]
    assert [item.pk for item in candidates if symptom in item.symptoms.all()] == [
        morning.pk
    ]


def test_reference_uses_time_not_creation_order(client, owner):
    now = timezone.now()
    day = timezone.localdate(now, timezone=ZoneInfo("America/Manaus")) - timedelta(
        days=1
    )
    for hour, period, value in [(19, "night", 110), (7, "morning", 120)]:
        data = payload(
            measured_at=datetime.combine(
                day, datetime.min.time(), ZoneInfo("America/Manaus")
            ).replace(hour=hour),
            period=period,
            systolic=value,
        )
        del data["synthetic"]
        BloodPressureRecord.objects.create(
            profile=owner.health_profile, measurement_date=day, **data
        )
    assert client.get(reverse("pressure")).context["latest"].period == "night"
