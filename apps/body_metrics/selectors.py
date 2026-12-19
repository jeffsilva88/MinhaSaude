from collections import deque
from datetime import date, datetime, time, timedelta
from decimal import Decimal
from zoneinfo import ZoneInfo

from django.core.paginator import Paginator
from django.db.models.functions import TruncDate
from django.utils import timezone

from apps.accounts.models import HealthProfile

from .models import WeighingSchedule, WeightGoal, WeightRecord

DAY = timedelta(days=1)


def average(values: list[Decimal]) -> Decimal | None:
    return sum(values) / len(values) if values else None


def evolution(daily: dict[date, Decimal], start: date, end: date) -> list[dict]:
    """Use prior observations across the filter boundary, never fill missing days."""
    window = deque()
    rows = []
    current = start - 6 * DAY
    while current <= end:
        while window and window[0][0] < current - 6 * DAY:
            window.popleft()
        value = daily.get(current)
        if value is not None:
            window.append((current, value))
        if current >= start:
            moving = average([v for _, v in window]) if value is not None else None
            rows.append({"date": current, "weight": value, "moving": moving})
        current += DAY
    return rows


def compare(daily: dict[date, Decimal], today: date) -> list:
    week = today - today.weekday() * DAY
    month = today.replace(day=1)
    year = month.replace(month=1)
    rows = []
    for label, start, previous in [
        ("Semana", week, week - 7 * DAY),
        ("Mês", month, (month - DAY).replace(day=1)),
        ("Ano", year, year.replace(year=year.year - 1)),
    ]:
        current = average([v for d, v in daily.items() if start <= d <= today])
        last = average([v for d, v in daily.items() if previous <= d < start])
        delta = current - last if current is not None and last is not None else None
        rows.append((label, current, last, delta))
    return rows


def summary(profile: HealthProfile, days: int) -> dict:
    zone = ZoneInfo(profile.timezone)
    today = timezone.localdate(timezone=zone)
    start = today - (days - 1) * DAY
    readings = WeightRecord.objects.filter(profile=profile)
    latest = readings.order_by("-measured_at", "-pk").first()
    first_day = min(start - 6 * DAY, date(today.year - 1, 1, 1))
    daily = dict(
        readings.filter(
            measured_at__gte=datetime.combine(first_day, time.min, tzinfo=zone)
        )
        .annotate(day=TruncDate("measured_at", tzinfo=zone))
        .order_by("day", "-measured_at", "-pk")
        .distinct("day")
        .values_list("day", "weight_kg")
    )
    initial = profile.initial_weight_kg
    goal = WeightGoal.objects.filter(profile=profile, status="active").first()
    target = goal.target_weight if goal else None
    current = latest.weight_kg if latest else None
    delta = current - initial if latest else None
    progress = (
        delta * 100 / (target - initial)
        if latest and target is not None and target != initial
        else None
    )
    rows = evolution(daily, start, today)
    weights = [r["weight"] for r in rows if r["weight"] is not None]
    return dict(
        latest=latest,
        initial=initial,
        target=target,
        current=current,
        delta=delta,
        percent=delta * 100 / initial if latest else None,
        bmi=current / (profile.height_cm / 100) ** 2 if latest else None,
        progress=progress,
        bar=max(0, min(100, progress)) if progress is not None else None,
        rows=rows,
        minimum=min(weights, default=None),
        maximum=max(weights, default=None),
        mean=average(weights),
        observed=len(weights),
        days=days,
        week_count=sum(d >= today - today.weekday() * DAY for d in daily),
        schedule=WeighingSchedule.objects.filter(profile=profile, active=True).first(),
        comparisons=compare(daily, today),
        goals=WeightGoal.objects.filter(profile=profile).order_by("-start_date", "-pk"),
    )


def records(profile: HealthProfile, form_class, page: str | None):
    model = form_class._meta.model
    query = model.objects.filter(profile=profile).order_by("-measured_at", "-pk")
    result = Paginator(query, 25).get_page(page)
    for item in result:
        item.details = [
            (model._meta.get_field(field).verbose_name, getattr(item, field))
            for field in form_class._meta.fields
            if field != "measured_at" and getattr(item, field) not in (None, "")
        ]
    return result
