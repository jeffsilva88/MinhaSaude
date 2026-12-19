"""Read contracts only. No external provider or clinical integration is enabled."""

from datetime import UTC, datetime
from decimal import Decimal
from typing import Protocol

from django.core.exceptions import ValidationError


class RelatedRecords(Protocol):
    def meal(self, profile_id: int, meal_id: int) -> tuple[int, datetime]: ...
    def medications(
        self, profile_id: int, at: datetime
    ) -> list[tuple[str, str, datetime]]: ...
    def laboratory_hba1c(self, profile_id: int) -> list[tuple[datetime, Decimal]]: ...


def minutes_after_meal(
    profile_id: int, measured_at: datetime, meal: tuple[int, datetime]
) -> Decimal:
    owner, consumed_at = meal
    if (
        owner != profile_id
        or consumed_at.utcoffset() is None
        or measured_at.utcoffset() is None
    ):
        raise ValidationError("Refeição indisponível.")
    elapsed = measured_at.astimezone(UTC) - consumed_at.astimezone(UTC)
    if elapsed.total_seconds() <= 0:
        raise ValidationError("A refeição deve preceder a medição.")
    return Decimal(str(elapsed.total_seconds())) / 60
