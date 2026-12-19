from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from django.conf import settings
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import Exists, F, OuterRef, Prefetch, Q
from django.db.models.functions import TruncDate
from django.utils import timezone

from apps.accounts.models import CustomUser, HealthProfile
from apps.accounts.services import ordinary
from apps.body_metrics.models import WeightRecord

from . import models as m
from .calculations import totals


def check(actor: CustomUser) -> None:
    if not settings.NUTRITION_SIMULATION or not ordinary(actor):
        raise PermissionDenied


def foods(profile: HealthProfile):
    return (
        m.Food.objects.filter(
            Q(owner=profile) | Q(owner=None, moderation_status="published")
        )
        .prefetch_related(
            "portions",
            Prefetch(
                "values",
                queryset=m.FoodNutrient.objects.select_related("nutrient").order_by(
                    "nutrient_id"
                ),
            ),
        )
        .order_by("name", "pk")
    )


def catalog(actor: CustomUser, search: str, favorites: bool, page):
    check(actor)
    profile = actor.health_profile
    query = (
        foods(profile)
        .filter(name__icontains=search)
        .annotate(favorite=Exists(profile.favorite_foods.filter(pk=OuterRef("pk"))))
    )
    if favorites:
        query = query.filter(favorite=True)
    return Paginator(query, 25).get_page(page)


def meals(profile: HealthProfile):
    return (
        m.MealRecord.objects.filter(profile=profile)
        .defer("private_photo")
        .order_by("-consumed_at", "-pk")
    )


def current_items(meal: m.MealRecord):
    return meal.items.filter(revision=meal.revision).order_by("pk")


def overview(actor: CustomUser, period: str, page) -> dict:
    check(actor)
    profile = actor.health_profile
    zone = ZoneInfo(profile.timezone)
    today = timezone.localdate(timezone=zone)
    start = {
        "day": today,
        "week": today - timedelta(days=today.weekday()),
        "month": today.replace(day=1),
        "year": today.replace(month=1, day=1),
    }[period]
    since = datetime.combine(start, time.min, tzinfo=zone)
    active = m.MealItem.objects.filter(
        meal__profile=profile,
        meal__consumed_at__gte=since,
        revision=F("meal__revision"),
    ).annotate(day=TruncDate("meal__consumed_at", tzinfo=zone))
    days = {}
    snapshots = []
    for day, snap in active.values_list("day", "nutrient_snapshot"):
        days.setdefault(day, []).append(snap)
        snapshots.append(snap)
    weights = dict(
        WeightRecord.objects.filter(profile=profile, measured_at__gte=since)
        .annotate(day=TruncDate("measured_at", tzinfo=zone))
        .order_by("day", "-measured_at", "-pk")
        .distinct("day")
        .values_list("day", "weight_kg")
    )
    comparison = []
    for day in sorted(days.keys() | weights.keys(), reverse=True):
        energy = next(
            (
                r
                for r in totals(days.get(day, []))
                if r["code"] == "energy" and r["unit"] == "kcal"
            ),
            None,
        )
        comparison.append((day, energy, weights.get(day)))
    records = Paginator(
        meals(profile)
        .annotate(
            has_photo=Exists(
                m.MealRecord.objects.filter(
                    pk=OuterRef("pk"), private_photo__isnull=False
                )
            )
        )
        .prefetch_related(
            Prefetch(
                "items",
                queryset=m.MealItem.objects.filter(revision=F("meal__revision")),
                to_attr="current",
            )
        ),
        25,
    ).get_page(page)
    return dict(
        period=period,
        records=records,
        totals=totals(snapshots),
        comparison=comparison,
        zone=profile.timezone,
    )
