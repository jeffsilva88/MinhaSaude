from unittest.mock import patch

import pytest
from django.contrib.auth import get_user_model
from django.db import IntegrityError, OperationalError, connection, transaction


@pytest.mark.django_db
def test_database_and_health(client):
    assert connection.vendor == "postgresql"
    assert connection.pg_version // 10000 == 17
    response = client.get("/healthz/")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
    assert "no-store" in response["Cache-Control"]


def test_unavailable(client):
    with patch("core.views.connection.cursor", side_effect=OperationalError("private")):
        response = client.get("/healthz/")
    assert response.status_code == 503
    assert response.json() == {"status": "unavailable"}


def test_post_rejected(client):
    assert client.post("/healthz/").status_code == 405


@pytest.mark.django_db
def test_account():
    user = get_user_model().objects.create_user(
        username=" FICTICIO ",
        email=" Pessoa@EXAMPLE.INVALID ",
        full_name="Pessoa Fictícia",
    )
    user.refresh_from_db()
    assert user.username == "ficticio"
    assert user.email == "pessoa@example.invalid"
    assert user.role == "user"
    assert not (user.is_staff or user.is_superuser or user.has_usable_password())
    assert user.get_short_name() == "Pessoa"


@pytest.mark.django_db
@pytest.mark.parametrize(
    "change",
    [
        {"username": "EXEMPLO"},
        {"email": "A@EXAMPLE.INVALID"},
        {"role": "other"},
        {"email": ""},
        {"full_name": ""},
    ],
)
def test_constraints(change):
    model = get_user_model()
    model.objects.create_user("exemplo", "a@example.invalid", full_name="Exemplo")
    fields = dict(username="outra", email="b@example.invalid", full_name="Outra")
    with pytest.raises(IntegrityError), transaction.atomic():
        model.objects.bulk_create([model(**(fields | change))])
