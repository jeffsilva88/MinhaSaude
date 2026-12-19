from datetime import date, datetime, time
from decimal import Decimal
from zoneinfo import ZoneInfo

from django.conf import settings
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import Count, Q, Sum
from django.db.models.functions import TruncDate, TruncMonth
from django.utils import timezone

from apps.accounts.models import CustomUser, HealthProfile
from apps.accounts.services import ordinary
from apps.goals.models import Goal
from core.periods import DAY, PERIODS, window

from .models import ActivityRecord, EnergyKind

DOMAIN = "physical_activity"
METRICS = {
    "frequency": ("weekly_days", "days", "Dias ativos"),
    "duration": ("weekly_minutes", "min", "Minutos"),
}


def check(actor: CustomUser) -> None:
    if not settings.ACTIVITY_SIMULATION or not ordinary(actor):
        raise PermissionDenied


def goals(profile: HealthProfile):
    return Goal.objects.filter(profile=profile, domain=DOMAIN).order_by(
        "-effective_from", "-pk"
    )


def overview(actor: CustomUser, period: str, anchor: str, page: str | None) -> dict:
    check(actor)
    profile = actor.health_profile
    zone = ZoneInfo(profile.timezone)
    today = timezone.localdate(timezone=zone)
    try:
        selected = date.fromisoformat(anchor)
    except ValueError:
        selected = today
    selected = max(profile.birth_date, min(today, selected))
    start, end = window(selected, period)
    query = ActivityRecord.objects.filter(profile=profile).order_by(
        "-started_at", "-pk"
    )

    def interval(left, right):
        return query.filter(
            started_at__gte=datetime.combine(left, time.min, tzinfo=zone),
            started_at__lt=datetime.combine(right, time.min, tzinfo=zone),
        )

    records = interval(start, end)
    day = TruncDate("started_at", tzinfo=zone)
    week = interval(*window(today, "week")).aggregate(
        frequency=Count(day, distinct=True), duration=Sum("duration_min")
    )
    history = goals(profile)
    active = {g.metric: g for g in history.filter(status="active")}
    cards = []
    for key, (metric, unit, label) in METRICS.items():
        goal = active.get(metric)
        value = week[key] or None
        progress = Decimal(value) * 100 / goal.target if goal and value else None
        cards.append(
            dict(
                key=key,
                label=label,
                value=value,
                goal=goal,
                progress=progress,
                bar=min(100, progress) if progress is not None else None,
            )
        )
    summary = records.aggregate(
        count=Count("pk"),
        days=Count(day, distinct=True),
        minutes=Sum("duration_min"),
        distance=Sum("distance_km"),
        distance_count=Count("distance_km"),
        reported=Sum("energy_kcal", filter=Q(energy_kind=EnergyKind.REPORTED)),
        estimated=Sum("energy_kcal", filter=Q(energy_kind=EnergyKind.ESTIMATED)),
        energy_count=Count("energy_kcal"),
    )
    previous = (
        interval(*window(start - DAY, period)).aggregate(total=Sum("duration_min"))[
            "total"
        ]
        if start > date.min
        else None
    )
    change = summary["minutes"] - previous if previous and summary["minutes"] else None
    bucket = TruncMonth("started_at", tzinfo=zone) if period == "year" else day
    grouped = (
        records.order_by()
        .annotate(bucket=bucket)
        .values("bucket")
        .annotate(minutes=Sum("duration_min"), sessions=Count("pk"))
    )
    by_day = {
        row["bucket"].date() if period == "year" else row["bucket"]: row
        for row in grouped
    }
    rows = []
    cursor = start
    while cursor < end and cursor <= today:
        label = cursor.strftime("%m/%Y" if period == "year" else "%d/%m")
        rows.append(
            {
                "label": label,
                "minutes": None,
                "sessions": None,
                **by_day.get(cursor, {}),
            }
        )
        cursor = window(cursor, "month")[1] if period == "year" else cursor + DAY
    return dict(
        zone=profile.timezone,
        latest=query.first(),
        cards=cards,
        goals=history,
        summary=summary,
        rows=rows,
        previous=previous,
        change=change,
        period=period,
        periods=PERIODS,
        start=start,
        finish=min(today, end - DAY),
        anchor=selected,
        back=start - DAY if start > profile.birth_date else None,
        forward=end if end <= today else None,
        records=Paginator(records, 25).get_page(page),
    )
