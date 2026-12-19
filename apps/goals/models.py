from django.db import models
from django.db.models import F, Q


class Goal(models.Model):
    """Vigência inclusiva no início e exclusiva no encerramento."""

    profile = models.ForeignKey("accounts.HealthProfile", on_delete=models.PROTECT)
    domain = models.CharField(max_length=50)
    metric = models.CharField(max_length=50)
    target = models.DecimalField(max_digits=16, decimal_places=3)
    unit = models.CharField(max_length=16)
    effective_from = models.DateTimeField()
    effective_until = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=12, default="active")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [
            models.Index(fields=["profile", "domain", "metric", "-effective_from"])
        ]
        constraints = [
            models.CheckConstraint(
                condition=~Q(domain="physical_activity")
                | Q(metric="weekly_days", unit="days", target__in=range(1, 8))
                | Q(metric="weekly_minutes", unit="min", target__gt=0),
                name="goal_activity_valid",
            ),
            models.UniqueConstraint(
                fields=["profile", "domain", "metric"],
                condition=Q(status="active"),
                name="goal_single_active",
            ),
            models.CheckConstraint(
                condition=Q(status="active", effective_until=None)
                | Q(
                    status="closed",
                    effective_until__isnull=False,
                    effective_until__gt=F("effective_from"),
                ),
                name="goal_period_valid",
            ),
            models.CheckConstraint(
                condition=~Q(domain="hydration")
                | Q(metric="daily_volume", unit="mL", target__gt=0),
                name="goal_hydration_valid",
            ),
        ]
