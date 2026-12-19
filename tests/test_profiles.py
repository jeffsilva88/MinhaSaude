import secrets
from unittest.mock import patch

import pytest
from django.core.exceptions import ValidationError
from django.urls import reverse

from apps.accounts.models import CustomUser, DeletionRequest, HealthProfile
from apps.accounts.services import issue_reset, redeem
from apps.audit.models import AuditLog
from apps.body_metrics.models import WeightGoal

pytestmark = pytest.mark.django_db

DATA = dict(
    full_name="Pessoa Fictícia",
    birth_date="1990-01-01",
    height_cm="170",
    initial_weight_kg="70",
    target_weight="70",
    health_goals="Objetivo fictício",
    timezone="America/Manaus",
)


@pytest.fixture
def owner(client):
    user = CustomUser.objects.create_user(
        "dono", "dono@example.invalid", full_name="Teste"
    )
    client.force_login(user)
    return user


def test_onboarding(client, owner):
    password = secrets.token_urlsafe(32)
    owner.set_password(password)
    owner.save()
    client.logout()
    assert client.post(
        reverse("login"), dict(identifier="dono", password=password)
    ).url == reverse("profile")
    assert client.get(reverse("profile")).status_code == 200
    response = client.post(reverse("profile"), DATA)
    assert response.context["recovery_key"]
    assert "no-store" in response["Cache-Control"]
    assert WeightGoal.objects.get().type == "maintain"
    assert HealthProfile.objects.get().user == owner
    assert not client.get(reverse("profile")).context.get("recovery_key")


@pytest.mark.parametrize(
    "invalid",
    [
        {"height_cm": "0"},
        {"birth_date": "2099-01-01"},
        {"birth_date": "2020-01-01"},
        {"timezone": "invalid"},
        {"target_weight": "-1"},
        {"health_goals": ""},
    ],
)
def test_invalid(client, owner, invalid):
    assert client.post(reverse("profile"), DATA | invalid).context["form"].errors
    assert not HealthProfile.objects.exists()


def test_correct(client, owner):
    client.post(reverse("profile"), DATA)
    profile = HealthProfile.objects.get()
    changes = dict(
        DATA,
        version=profile.updated_at.isoformat(),
        height_cm=190,
        target_weight=50,
        health_goals="Corrigido",
        confirm=True,
    )
    assert client.post(reverse("profile"), changes).context["form"].errors
    changes["reason"] = "Erro de digitação"
    assert client.post(reverse("profile"), changes).status_code == 302
    assert client.post(reverse("profile"), changes).context["form"].errors
    profile.refresh_from_db()
    assert profile.height_cm == 170 and WeightGoal.objects.get().target_weight == 70
    assert profile.health_goals == "Corrigido"
    event = AuditLog.objects.get(operation="correct")
    assert event.actor == owner and b"Corrigido" not in bytes(event.protected_event)
    history = client.get(reverse("history"))
    assert ("Objetivos", "Objetivo fictício", "Corrigido") in history.context["events"][
        0
    ]["changes"]
    assert "Erro de digitação" in history.content.decode()


def test_atomic(client, owner):
    with (
        patch("apps.audit.services.record", side_effect=RuntimeError),
        pytest.raises(RuntimeError),
    ):
        client.post(reverse("profile"), DATA)
    owner.refresh_from_db()
    assert owner.full_name == "Teste"
    assert not HealthProfile.objects.exists() and not WeightGoal.objects.exists()


@pytest.mark.parametrize("role", ["admin", "professional", "user"])
def test_isolation(client, owner, role):
    client.post(reverse("profile"), DATA)
    other = CustomUser.objects.create_user(
        "outro", "outro@example.invalid", full_name="Outro", role=role
    )
    client.force_login(other)
    for route in ["profile", "history", "deletion"]:
        response = client.get(reverse(route), {"user_id": owner.pk})
        assert response.status_code == (200 if role == "user" else 403)
        assert DATA["health_goals"] not in response.content.decode()
    response = client.post(
        reverse("profile"), dict(DATA, user_id=owner.pk, health_goals="Outro")
    )
    assert response.status_code == (200 if role == "user" else 403)
    assert HealthProfile.objects.get(user=owner).health_goals == DATA["health_goals"]
    client.post(reverse("deletion"), dict(user_id=owner.pk, confirm=True))
    assert not DeletionRequest.objects.filter(user=owner).exists()


def test_deletion(client, owner):
    client.post(reverse("profile"), DATA)
    for _ in range(2):
        assert client.post(reverse("deletion"), dict(confirm=True)).status_code == 302
    assert DeletionRequest.objects.get().status == "pending"
    assert AuditLog.objects.get(operation="request").actor == owner
    assert HealthProfile.objects.get().user == owner


def test_admin_code_insufficient(client, owner):
    key = client.post(reverse("profile"), DATA).context["recovery_key"]
    admin = CustomUser.objects.create_user(
        "gestor", "gestor@example.invalid", full_name="Gestor", role="admin"
    )
    code = issue_reset(admin, owner.username, True)
    password = secrets.token_urlsafe(32)
    with pytest.raises(ValidationError):
        redeem(code, password)
    redeem(code, password, key)
    owner.refresh_from_db()
    assert owner.check_password(password)


def test_dashboard_entry(client, owner):
    assert client.get(reverse("dashboard")).url == reverse("profile")
    client.post(reverse("profile"), DATA)
    assert client.get(reverse("dashboard")).url == reverse("account")


def test_audit_append_only(client, owner):
    from django.db import DatabaseError, transaction

    client.post(reverse("profile"), DATA)
    with pytest.raises(DatabaseError), transaction.atomic():
        AuditLog.objects.update(operation="modified")
    assert AuditLog.objects.get().operation == "create"


def test_correction_rolls_back(client, owner):
    client.post(reverse("profile"), DATA)
    changes = dict(
        DATA,
        version=HealthProfile.objects.get().updated_at.isoformat(),
        confirm=True,
        reason="Teste",
        initial_weight_kg="80",
        full_name="Outro",
    )
    with (
        patch("apps.audit.services.record", side_effect=RuntimeError),
        pytest.raises(RuntimeError),
    ):
        client.post(reverse("profile"), changes)
    owner.refresh_from_db()
    assert owner.full_name == DATA["full_name"]
    assert (
        HealthProfile.objects.get().initial_weight_kg
        == WeightGoal.objects.get().starting_weight
        == 70
    )
