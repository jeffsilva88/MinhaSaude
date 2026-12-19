from datetime import date, datetime, time, timedelta
from decimal import Decimal
from statistics import mean, median, pstdev
from zoneinfo import ZoneInfo

from django.conf import settings
from django.core.paginator import Paginator
from django.db.models.functions import TruncDate
from django.utils import timezone

from apps.accounts.models import CustomUser
from apps.body_metrics.models import WeightRecord

from .models import BloodPressureHealthProfile, BloodPressureRecord, BloodPressureTarget
from .services import require_access

DAY = timedelta(days=1)


def statistics(records: list[BloodPressureRecord], field: str) -> dict:
    values = [Decimal(getattr(record, field)) for record in records]
    avg = mean(values) if values else None
    deviation = pstdev(values) if values else None
    return dict(
        average=avg,
        minimum=min(values, default=None),
        maximum=max(values, default=None),
        median=median(values) if values else None,
        deviation=deviation,
        cv=deviation * 100 / avg if avg else None,
    )


def _band(value: int, low: int, high: int) -> str:
    if value < low:
        return "Abaixo"
    if value > high:
        return "Acima"
    return "Dentro"


def coverage(records: list[BloodPressureRecord]) -> dict:
    """Cada leitura é avaliada antes de reduzir a série à referência diária."""
    totals = dict.fromkeys(("Dentro", "Abaixo", "Acima", "Mista"), 0)
    targets = []
    if records and settings.PRESSURE_SIMULATION and settings.PRESSURE_TARGETS:
        targets = list(
            BloodPressureTarget.objects.filter(
                profile_id=records[0].profile_id,
                professional__role="professional",
                professional__is_active=True,
                professional__professional_verified=True,
            )
        )
    for record in records:
        matches = [
            t
            for t in targets
            if t.profile_id == record.profile_id
            and t.context == record.condition
            and t.effective_from <= record.measurement_date
            and (not t.effective_until or record.measurement_date <= t.effective_until)
        ]
        if len(matches) != 1:
            continue
        target = matches[0]
        top = _band(record.systolic, target.systolic_min, target.systolic_max)
        bottom = _band(record.diastolic, target.diastolic_min, target.diastolic_max)
        totals[top if top == bottom else "Mista"] += 1
    count = sum(totals.values())
    return dict(
        classified=count,
        shares={
            label: Decimal(n) * 100 / count if count else None
            for label, n in totals.items()
        },
    )


def overview(actor: CustomUser, period: str, page: str | None) -> dict:
    require_access(actor)
    profile = actor.health_profile
    zone = ZoneInfo(profile.timezone)
    today = timezone.localdate(timezone=zone)
    week = today - DAY * today.weekday()
    month = today.replace(day=1)
    previous = (month - DAY).replace(day=1)
    start = {"day": today, "week": week, "month": month}[period]
    query = BloodPressureRecord.objects.filter(profile=profile).order_by(
        "-measured_at", "-pk"
    )
    recent = list(
        query.filter(measurement_date__range=(min(previous, week - 7 * DAY), today))
    )
    selected = [r for r in recent if r.measurement_date >= start]
    daily = {r.measurement_date: r for r in reversed(selected)}
    references = list(daily.values())
    weights = dict(
        WeightRecord.objects.filter(
            profile=profile,
            measured_at__gte=datetime.combine(start, time.min, tzinfo=zone),
        )
        .annotate(day=TruncDate("measured_at", tzinfo=zone))
        .order_by("day", "-measured_at", "-pk")
        .distinct("day")
        .values_list("day", "weight_kg")
    )
    rows = []
    for index in range((today - start).days + 1):
        day = start + index * DAY
        record = daily.get(day)
        rows.append(
            dict(
                date=day,
                systolic=record.systolic if record else None,
                diastolic=record.diastolic if record else None,
                heart_rate=record.heart_rate if record else None,
                weight=weights.get(day),
            )
        )
    indicators = []
    for field, label in (
        ("systolic", "PAS (mmHg)"),
        ("diastolic", "PAD (mmHg)"),
        ("heart_rate", "Pulso (bpm)"),
    ):
        indicators.append(
            (
                label,
                statistics(selected, field),
                statistics(references, field)["average"],
            )
        )
    trends = []
    for label, current, prior in (
        ("Dia", today, today - DAY),
        ("Semana", week, week - 7 * DAY),
        ("Mês", month, previous),
    ):
        a = [r for r in recent if r.measurement_date >= current]
        b = [r for r in recent if prior <= r.measurement_date < current]
        changes = []
        for field in ("systolic", "diastolic"):
            changes.append(
                mean(Decimal(getattr(r, field)) for r in a)
                - mean(Decimal(getattr(r, field)) for r in b)
                if a and b
                else None
            )
        trends.append((label, *changes))
    # Sem horários validados, apenas dias encerrados têm dois períodos decorridos.
    setup = BloodPressureHealthProfile.objects.filter(profile=profile).first()
    first = query.last()
    starts = [first.measurement_date] if first else []
    if setup:
        starts.append(timezone.localdate(setup.created_at, timezone=zone))
    since = max(start, min(starts)) if starts else today
    expected = max(0, (today - since).days * 2)
    completed = sum(since <= r.measurement_date < today for r in selected)
    return dict(
        period=period,
        zone=profile.timezone,
        latest=query.first(),
        count=len(selected),
        daily_count=len(daily),
        indicators=indicators,
        rows=rows,
        trends=trends,
        completed=completed,
        expected=expected,
        regularity=Decimal(completed) * 100 / expected if expected else None,
        records=Paginator(query.prefetch_related("symptoms"), 25).get_page(page),
        **coverage(selected),
    )


def alert_candidates(actor: CustomUser, day: date) -> list[BloodPressureRecord]:
    """Entregar todas as leituras do titular às futuras regras, inclusive sintomas."""
    require_access(actor)
    return list(
        BloodPressureRecord.objects.filter(profile__user=actor, measurement_date=day)
        .prefetch_related("symptoms")
        .order_by("measured_at", "pk")
    )
