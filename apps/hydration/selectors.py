from datetime import date, datetime, time
from zoneinfo import ZoneInfo

from django.conf import settings
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import Sum
from django.db.models.functions import TruncDate
from django.utils import timezone

from apps.accounts.models import CustomUser, HealthProfile
from apps.accounts.services import ordinary
from apps.goals.models import Goal
from core.periods import DAY, PERIODS, window

from .models import HydrationRecord, HydrationReminder


def check(actor: CustomUser) -> None:
    if not settings.HYDRATION_SIMULATION or not ordinary(actor):
        raise PermissionDenied


def goals(profile: HealthProfile):
    return Goal.objects.filter(
        profile=profile, domain="hydration", metric="daily_volume"
    ).order_by("-effective_from", "-pk")


def reminders_due(profile: HealthProfile) -> bool:
    now = timezone.localtime(timezone=ZoneInfo(profile.timezone))
    return (
        HydrationReminder.objects.filter(
            profile=profile, enabled=True, local_time__lte=now.time()
        )
        .exclude(dismissed_on=now.date())
        .exists()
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
    selected = min(today, max(profile.birth_date, selected))
    start, end = window(selected, period)
    prior = window(start - DAY, period)[0] if start > date.min else None
    query = HydrationRecord.objects.filter(profile=profile)

    def midnight(day):
        return datetime.combine(day, time.min, tzinfo=zone)

    readings = query.filter(
        consumed_at__gte=midnight(start), consumed_at__lt=midnight(end)
    )
    daily = dict(
        query.filter(
            consumed_at__gte=midnight(prior or start), consumed_at__lt=midnight(end)
        )
        .annotate(day=TruncDate("consumed_at", tzinfo=zone))
        .values("day")
        .annotate(total=Sum("volume_ml"))
        .values_list("day", "total")
    )
    totals = [value for day, value in daily.items() if day >= start]
    previous = [value for day, value in daily.items() if day < start]
    total = sum(totals) if totals else None
    change = total - sum(previous) if totals and previous else None
    current = (
        daily.get(today)
        if start <= today < end
        else query.filter(
            consumed_at__gte=midnight(today), consumed_at__lt=midnight(today + DAY)
        ).aggregate(volume=Sum("volume_ml"))["volume"]
    )
    history = goals(profile)
    goal = history.filter(status="active").first()
    progress = current * 100 / goal.target if current is not None and goal else None
    rows = []
    cursor = start
    while cursor < end and cursor <= today:
        if period == "year":
            group = [
                v
                for d, v in daily.items()
                if d.year == cursor.year and d.month == cursor.month
            ]
            rows.append(
                dict(
                    label=cursor.strftime("%m/%Y"), volume=sum(group) if group else None
                )
            )
            cursor = window(cursor, "month")[1]
        else:
            rows.append(dict(label=cursor.strftime("%d/%m"), volume=daily.get(cursor)))
            cursor += DAY
    return dict(
        zone=profile.timezone,
        today=current,
        goal=goal,
        progress=progress,
        bar=min(progress, 100) if progress is not None else None,
        goals=history,
        reminder=HydrationReminder.objects.filter(
            profile=profile, enabled=True
        ).first(),
        period=period,
        periods=PERIODS,
        start=start,
        anchor=selected,
        finish=min(end - DAY, today),
        back=start - DAY if start > profile.birth_date else None,
        forward=end if end <= today else None,
        total=total,
        change=change,
        previous=sum(previous) if previous else None,
        observed=len(totals),
        average=total / len(totals) if totals else None,
        rows=rows,
        latest=query.order_by("-consumed_at", "-pk").first(),
        records=Paginator(readings.order_by("-consumed_at", "-pk"), 25).get_page(page),
    )
