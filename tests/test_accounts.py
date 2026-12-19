import secrets
from datetime import timedelta

import pytest
from django.test import Client
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import CustomUser, PasswordReset, ProfessionalGrant
from apps.accounts.services import can_read

pytestmark = pytest.mark.django_db


@pytest.fixture
def users():
    def create(name, role):
        return CustomUser.objects.create_user(
            name, f"{name}@example.invalid", full_name=name, role=role
        )

    return (
        create("titular", "user"),
        create("outro", "user"),
        create("gestor", "admin"),
        create("prof", "professional"),
    )


def test_register_login(client):
    password = secrets.token_urlsafe(32)
    data = dict(
        username="Teste",
        email="Um@example.invalid",
        full_name="Pessoa",
        password1=password,
        password2=password,
        role="admin",
        is_superuser="1",
        is_staff="1",
        professional_verified="1",
    )
    assert client.post(reverse("register"), data).status_code == 302
    user = CustomUser.objects.get()
    assert user.role == "user" and not (
        user.is_staff or user.is_superuser or user.professional_verified
    )
    assert user.check_password(password)
    for identifier in ("TESTE", "UM@example.invalid"):
        assert (
            client.post(
                reverse("login"), dict(identifier=identifier, password=password)
            ).status_code
            == 302
        )
        assert client.get(reverse("account")).context["user"] == user
        assert client.get(reverse("logout")).status_code == 405
        assert client.post(reverse("logout")).status_code == 302
        assert client.get(reverse("account")).status_code == 302
    user.is_active = False
    user.save()
    client.post(reverse("login"), dict(identifier="teste", password=password))
    assert "_auth_user_id" not in client.session


def test_limit(client):
    for i in range(11):
        response = client.post(
            reverse("login"),
            dict(identifier="unknown", password="invalid"),
            HTTP_X_FORWARDED_FOR=str(i),
        )
        assert response.status_code == (200 if i < 10 else 429)


@pytest.mark.parametrize(
    "route", ["register", "login", "issue", "reset", "logout", "grants"]
)
def test_csrf(route):
    assert Client(enforce_csrf_checks=True).post(reverse(route)).status_code == 403


def test_reset(client, users):
    owner, other, admin, prof = users
    data = {"username": owner.username, "verified": "on"}
    previous = Client()
    previous.force_login(owner)
    for actor in (other, prof, owner):
        client.force_login(actor)
        assert client.post(reverse("issue"), data).status_code == 403
    client.force_login(admin)
    client.post(reverse("issue"), {"username": owner.username})
    assert not PasswordReset.objects.exists()
    assert (
        client.post(reverse("issue"), dict(data, username=admin.username)).status_code
        == 404
    )
    response = client.post(reverse("issue"), data)
    code = response.context["code"]
    assert code != PasswordReset.objects.get().digest
    assert "no-store" in response["Cache-Control"]
    assert previous.get(reverse("account")).status_code == 302
    client.logout()
    password = secrets.token_urlsafe(32)
    payload = dict(code=code, password=password, confirmation=password)
    assert client.post(reverse("reset"), payload).status_code == 302
    owner.refresh_from_db()
    assert owner.check_password(password)
    assert client.post(reverse("reset"), payload).context["form"].errors


def test_expired(client, users):
    owner, _, admin, _ = users
    client.force_login(admin)
    code = client.post(
        reverse("issue"), dict(username=owner.username, verified=True)
    ).context["code"]
    PasswordReset.objects.update(expires_at=timezone.now() - timedelta(seconds=1))
    password = secrets.token_urlsafe(32)
    assert (
        client.post(
            reverse("reset"), dict(password=password, confirmation=password, code=code)
        )
        .context["form"]
        .errors
    )
    assert PasswordReset.objects.get().used_at is None


def test_permissions(client, users, settings):
    owner, other, admin, prof = users
    scope = "synthetic"
    assert can_read(owner, owner, scope)
    assert not any(can_read(actor, owner, scope) for actor in (other, admin, prof))
    client.force_login(owner)
    assert (
        client.get(reverse("account"), {"user_id": other.pk}).context["user"] == owner
    )
    data = dict(username=prof.username, scope=scope, days=1, owner=other.pk)
    assert client.post(reverse("grants"), data).status_code == 403
    settings.PROFESSIONAL_ACCESS_ENABLED = True
    settings.PROFESSIONAL_SCOPES = (scope,)
    assert client.post(reverse("grants"), data).status_code == 403
    prof.professional_verified = True
    prof.save()
    assert client.post(reverse("grants"), data).status_code == 302
    grant = ProfessionalGrant.objects.get()
    assert grant.owner == owner
    assert can_read(prof, owner, scope) and not can_read(prof, owner, "other")
    assert not can_read(prof, other, scope)
    url = reverse("revoke", args=[grant.pk])
    for actor in (other, prof, admin):
        client.force_login(actor)
        assert client.post(url).status_code == 404
        assert can_read(prof, owner, scope)
    client.force_login(owner)
    settings.PROFESSIONAL_ACCESS_ENABLED = False
    assert not can_read(prof, owner, scope)
    assert client.post(url).status_code == 302
    settings.PROFESSIONAL_ACCESS_ENABLED = True
    assert not can_read(prof, owner, scope)


def test_bootstrap(monkeypatch):
    from django.core.management import call_command

    answers = iter(["gestor", "Gestor", "gestor@example.invalid"])
    password = secrets.token_urlsafe(32)
    monkeypatch.setattr("builtins.input", lambda _: next(answers))
    monkeypatch.setattr(
        "apps.accounts.management.commands.create_account_admin.getpass",
        lambda _: password,
    )
    call_command("create_account_admin")
    admin = CustomUser.objects.get()
    assert admin.role == "admin" and admin.check_password(password)
    assert not (admin.is_superuser or admin.is_staff)
