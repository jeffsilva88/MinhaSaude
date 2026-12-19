import base64
import hashlib
import json
from datetime import timedelta

from cryptography.fernet import Fernet
from django.conf import settings
from django.core.exceptions import PermissionDenied
from django.core.paginator import Page, Paginator
from django.utils import timezone

from apps.accounts.models import CustomUser, HealthProfile

from .models import AuditLog


def cipher() -> Fernet:
    key = hashlib.sha256(settings.AUDIT_KEY.encode()).digest()
    return Fernet(base64.urlsafe_b64encode(key))


def metadata(event: AuditLog) -> list:
    return [
        event.actor_id,
        event.profile_id,
        event.entity,
        event.object_id,
        event.operation,
        event.occurred_at.isoformat(),
    ]


def record(
    actor: CustomUser,
    profile: HealthProfile | None,
    entity: str,
    pk: int,
    operation: str,
    before: dict,
    after: dict,
    reason: str,
) -> None:
    event = AuditLog(
        actor=actor,
        profile=profile,
        entity=entity,
        object_id=pk,
        operation=operation,
        occurred_at=timezone.now(),
    )
    payload = dict(metadata=metadata(event), before=before, after=after, reason=reason)
    event.protected_event = cipher().encrypt(json.dumps(payload, default=str).encode())
    event.save(force_insert=True)


def history(
    actor: CustomUser, page: str | None = None, days: int | None = None
) -> Page:
    from apps.accounts.services import ordinary

    if not ordinary(actor):
        raise PermissionDenied
    query = AuditLog.objects.filter(profile__user=actor, actor=actor).order_by(
        "-occurred_at", "-pk"
    )
    if days:
        query = query.filter(occurred_at__gte=timezone.now() - timedelta(days=days))
    result = Paginator(query, 25).get_page(page)
    rows = []
    for event in result.object_list:
        payload = json.loads(cipher().decrypt(bytes(event.protected_event)))
        if metadata(event) != payload["metadata"]:
            raise PermissionDenied
        rows.append(
            dict(
                time=event.occurred_at,
                reason=payload["reason"],
                changes=[
                    (key, payload["before"].get(key, "—"), value)
                    for key, value in payload["after"].items()
                    if payload["before"].get(key) != value
                ],
            )
        )
    result.object_list = rows
    return result
