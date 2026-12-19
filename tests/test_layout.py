from datetime import timedelta

import pytest
from django.contrib.staticfiles import finders
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import CustomUser, HealthProfile
from apps.audit.services import record


@pytest.mark.parametrize("route", ["login", "register", "reset"])
def test_public_assets(client, route):
    html = client.get(reverse(route)).content.decode()
    assert "https://" not in html and "http://" not in html
    assert 'href="#content"' in html and 'id="theme"' in html
    for asset in (
        "vendor/bootstrap.min.css",
        "vendor/lucide.min.js",
        "site.css",
        "site.js",
        "theme.js",
    ):
        assert finders.find(asset) and f"/static/{asset}" in html
    assert finders.find("lake.svg")
    assert finders.find("vendor/inter-latin-wght-normal.woff2")


@pytest.mark.django_db
def test_history_pages(client):
    user = CustomUser.objects.create_user(
        "teste", "teste@example.invalid", full_name="Teste"
    )
    profile = HealthProfile.objects.create(
        user=user,
        height_cm=170,
        initial_weight_kg=70,
        birth_date="1990-01-01",
        health_goals="Teste",
    )
    for i in range(26):
        record(
            user,
            profile,
            "health_profile",
            profile.pk,
            "correct",
            {},
            {"Nome": "Teste"},
            f"Exemplo {i}",
        )
    client.force_login(user)
    response = client.get(reverse("history"), {"period": "30"})
    assert len(response.context["events"]) == 25
    assert b"period=30&amp;page=2" in response.content
    assert len(client.get(reverse("history"), {"page": 2}).context["events"]) == 1
    with pytest.MonkeyPatch.context() as patch:
        future = timezone.now() + timedelta(days=8)
        from types import SimpleNamespace

        patch.setattr(
            "apps.audit.services.timezone", SimpleNamespace(now=lambda: future)
        )
        assert not client.get(reverse("history"), {"period": "7"}).context["events"]
