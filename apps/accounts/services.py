import secrets
from datetime import timedelta

from django.conf import settings
from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.http import Http404, HttpRequest
from django.utils import timezone
from django.utils.crypto import salted_hmac

from apps.audit import services as audit

from .models import AttemptWindow, CustomUser, PasswordReset, ProfessionalGrant
from .selectors import active_grants


def digest(namespace: str, value: str) -> str:
    return salted_hmac(namespace, value, algorithm="sha256").hexdigest()


@transaction.atomic
def limited(request: HttpRequest, identifier: str) -> bool:
    now = timezone.now()
    cutoff = now - timedelta(minutes=15)
    AttemptWindow.objects.filter(started_at__lte=cutoff).delete()
    for kind, value, limit in [
        ("address", request.META.get("REMOTE_ADDR", ""), 50),
        ("identity", identifier, 10),
    ]:
        window, _ = AttemptWindow.objects.select_for_update().get_or_create(
            key=digest(kind, value), defaults={"started_at": now}
        )
        if window.attempts >= limit:
            return True
        window.attempts += 1
        window.save(update_fields=["attempts"])
    return False


def sign_in(request: HttpRequest, identifier: str, password: str) -> CustomUser | None:
    username = identifier
    if "@" in identifier:
        username = (
            CustomUser.objects.filter(email=identifier)
            .values_list("username", flat=True)
            .first()
        )
        if not username:
            CustomUser().set_password(password)
            return None
    return authenticate(request, username=username, password=password)


def ordinary(user: CustomUser) -> bool:
    return (
        user.is_active
        and not user.is_staff
        and not user.is_superuser
        and user.role == CustomUser.Role.USER
    )


@transaction.atomic
def issue_reset(actor: CustomUser, username: str, verified: bool) -> str:
    if not verified or not actor.is_active or actor.role != CustomUser.Role.ADMIN:
        raise PermissionDenied
    user = (
        CustomUser.objects.select_for_update().filter(username=username.lower()).first()
    )
    if not user or not ordinary(user):
        raise Http404
    code = secrets.token_urlsafe(32)
    PasswordReset.objects.update_or_create(
        user=user,
        defaults={
            "issued_by": actor,
            "digest": digest("reset", code),
            "expires_at": timezone.now() + timedelta(minutes=15),
            "used_at": None,
        },
    )
    user.set_unusable_password()
    user.save(update_fields=["password", "updated_at"])
    audit.record(
        actor,
        None,
        "account",
        user.pk,
        "reset_issued",
        {},
        {"Recuperação": "Emitida"},
        "Identidade confirmada",
    )
    return code


@transaction.atomic
def redeem(code: str, password: str, recovery_key: str = "") -> None:
    candidates = PasswordReset.objects.filter(
        digest=digest("reset", code), used_at=None
    )
    user = (
        CustomUser.objects.select_for_update()
        .filter(pk__in=candidates.values("user_id"))
        .first()
    )
    reset = candidates.select_for_update().filter(expires_at__gt=timezone.now()).first()
    if not user or not reset or not ordinary(user):
        raise ValidationError("Código inválido ou expirado.")
    if hasattr(user, "health_profile") and not secrets.compare_digest(
        user.health_profile.recovery_digest, digest("profile", recovery_key)
    ):
        raise ValidationError("Código ou chave de recuperação inválidos.")
    validate_password(password, user)
    user.set_password(password)
    user.save(update_fields=["password", "updated_at"])
    reset.used_at = timezone.now()
    reset.save(update_fields=["used_at"])
    audit.record(
        user,
        None,
        "account",
        user.pk,
        "reset_used",
        {},
        {"Recuperação": "Concluída"},
        "Troca de senha",
    )


def eligible(user: CustomUser, scope: str) -> bool:
    return (
        settings.PROFESSIONAL_ACCESS_ENABLED
        and scope in settings.PROFESSIONAL_SCOPES
        and user.is_active
        and user.role == CustomUser.Role.PROFESSIONAL
        and user.professional_verified
        and not user.is_staff
        and not user.is_superuser
    )


def can_read(actor: CustomUser, owner: CustomUser, scope: str) -> bool:
    if not actor.is_authenticated or not ordinary(owner):
        return False
    if actor.pk == owner.pk:
        return ordinary(actor)
    return (
        eligible(actor, scope)
        and active_grants(owner)
        .filter(
            professional=actor,
            scope=scope,
            professional__professional_verified=True,
            professional__is_active=True,
            professional__role=CustomUser.Role.PROFESSIONAL,
            professional__is_staff=False,
            professional__is_superuser=False,
        )
        .exists()
    )


@transaction.atomic
def grant(owner: CustomUser, username: str, scope: str, days: int) -> None:
    professional = CustomUser.objects.filter(username=username.lower()).first()
    if (
        not ordinary(owner)
        or not professional
        or not eligible(professional, scope)
        or days < 1
    ):
        raise PermissionDenied
    now = timezone.now()
    owner.grants.filter(
        professional=professional, scope=scope, revoked_at=None, expires_at__lte=now
    ).update(revoked_at=now)
    item = ProfessionalGrant.objects.create(
        owner=owner,
        professional=professional,
        scope=scope,
        expires_at=now + timedelta(days=days),
    )

    audit.record(
        owner,
        None,
        "grant",
        item.pk,
        "grant",
        {},
        {"Escopo": scope, "Profissional": professional.pk},
        "Autorização",
    )


@transaction.atomic
def revoke(owner: CustomUser, pk: int) -> None:
    if not ordinary(owner) or not owner.grants.filter(pk=pk, revoked_at=None).update(
        revoked_at=timezone.now()
    ):
        raise Http404
    audit.record(
        owner,
        None,
        "grant",
        pk,
        "revoke",
        {"Ativo": True},
        {"Ativo": False},
        "Revogação",
    )
