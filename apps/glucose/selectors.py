from datetime import timedelta
from decimal import Decimal
from statistics import mean, median, pstdev

from django.conf import settings
from django.core.paginator import Paginator
from django.utils import timezone

from apps.accounts.models import CustomUser

from .models import Condition, GlucoseHealthProfile, GlucoseRecord, GlucoseTarget
from .services import check_access

DAY = timedelta(days=1)


def statistics(records: list[GlucoseRecord]) -> dict:
    values = [r.glucose_value for r in records]
    avg = mean(values) if values else None
    deviation = pstdev(values) if values else None
    grouped = []
    for condition in (Condition.FASTING, Condition.BEFORE, Condition.AFTER):
        group = [r.glucose_value for r in records if r.condition == condition]
        grouped.append((condition.label, mean(group) if group else None))
    return dict(
        count=len(values),
        average=avg,
        minimum=min(values, default=None),
        maximum=max(values, default=None),
        median=median(values) if values else None,
        deviation=deviation,
        cv=deviation * 100 / avg if avg else None,
        grouped=grouped,
    )


def coverage(records: list[GlucoseRecord]) -> dict:
    counts = [0, 0, 0]
    if settings.GLUCOSE_TARGETS and records:
        targets = list(
            GlucoseTarget.objects.filter(
                profile_id=records[0].profile_id,
                professional__role="professional",
                professional__professional_verified=True,
                professional__is_active=True,
            )
        )
        for record in records:
            matches = [
                t
                for t in targets
                if t.profile_id == record.profile_id
                and t.condition == record.condition
                and t.effective_from <= record.measurement_date
                and (
                    not t.effective_until
                    or record.measurement_date <= t.effective_until
                )
            ]
            if len(matches) == 1:
                target = matches[0]
                value = record.glucose_value
                counts[
                    0
                    if value < target.lower_limit
                    else 2
                    if value > target.upper_limit
                    else 1
                ] += 1
    total = sum(counts)
    return dict(
        classified=total,
        shares=[
            (label, Decimal(n) * 100 / total if total else None)
            for label, n in zip(("Abaixo", "Dentro", "Acima"), counts, strict=True)
        ],
    )


def overview(actor: CustomUser, period: str, page: str | None) -> dict:
    check_access(actor)
    profile = actor.health_profile
    today = timezone.localdate()
    week = today - DAY * today.weekday()
    month = today.replace(day=1)
    previous = (month - DAY).replace(day=1)
    start = {"day": today, "week": week, "month": month}[period]
    query = GlucoseRecord.objects.filter(profile=profile).order_by("-measurement_date")
    recent = list(
        query.filter(
            measurement_date__gte=min(previous, week - 7 * DAY),
            measurement_date__lte=today,
        )
    )
    selected = [r for r in recent if r.measurement_date >= start]
    by_day = {r.measurement_date: r.glucose_value for r in selected}
    rows = [
        {"date": d, "value": by_day.get(d)}
        for d in (start + i * DAY for i in range((today - start).days + 1))
    ]
    trends = []
    for label, current, prior in (
        ("Semana", week, week - 7 * DAY),
        ("Mês", month, previous),
    ):
        a = [r.glucose_value for r in recent if r.measurement_date >= current]
        b = [r.glucose_value for r in recent if prior <= r.measurement_date < current]
        trends.append((label, mean(a) - mean(b) if a and b else None))
    first = query.last()
    setup = GlucoseHealthProfile.objects.filter(profile=profile).first()
    starts = [first.measurement_date] if first else []
    if setup:
        starts.append(timezone.localdate(setup.created_at))
    expected = (today - max(start, min(starts))).days + 1 if starts else 0
    return dict(
        period=period,
        zone=profile.timezone,
        latest=query.first(),
        today_record=next((r for r in selected if r.measurement_date == today), None),
        rows=rows,
        trends=trends,
        regularity=Decimal(len(selected)) * 100 / expected if expected else None,
        expected=expected,
        records=Paginator(
            query.select_related("meal")
            .defer("meal__private_photo")
            .prefetch_related("symptoms"),
            25,
        ).get_page(page),
        **statistics(selected),
        **coverage(selected),
    )
