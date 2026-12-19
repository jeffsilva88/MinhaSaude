from django.db.models import QuerySet
from django.utils import timezone

from .models import CustomUser, ProfessionalGrant


def active_grants(owner: CustomUser) -> QuerySet[ProfessionalGrant]:
    return owner.grants.filter(
        revoked_at=None, expires_at__gt=timezone.now()
    ).select_related("professional")
