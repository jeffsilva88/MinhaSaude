from django.db import models
from django.db.models import Q


class Intensity(models.TextChoices):
    LIGHT = "light", "Leve"
    MODERATE = "moderate", "Moderada"
    HIGH = "high", "Intensa"


class EnergyKind(models.TextChoices):
    REPORTED = "reported", "Informada"
    ESTIMATED = "estimated", "Estimada"


class ActivityRecord(models.Model):
    profile = models.ForeignKey("accounts.HealthProfile", on_delete=models.PROTECT)
    type = models.CharField("Atividade", max_length=100)
    started_at = models.DateTimeField("Início da atividade")
    duration_min = models.DecimalField("Duração (min)", max_digits=10, decimal_places=3)
    distance_km = models.DecimalField(
        "Distância (km, opcional)",
        max_digits=10,
        decimal_places=3,
        null=True,
        blank=True,
    )
    intensity = models.CharField(
        "Intensidade percebida", max_length=12, choices=Intensity
    )
    energy_kcal = models.DecimalField(
        "Gasto energético (kcal, opcional)",
        max_digits=12,
        decimal_places=3,
        null=True,
        blank=True,
    )
    energy_kind = models.CharField(
        "Tipo de valor energético", choices=EnergyKind, max_length=12, blank=True
    )
    energy_source = models.CharField(
        "Origem do valor energético", max_length=150, blank=True
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [models.Index(fields=["profile", "-started_at", "-id"])]
        constraints = [
            models.CheckConstraint(
                condition=~Q(type="")
                & Q(
                    duration_min__gt=0,
                    distance_km__gt=0,
                    intensity__in=Intensity.values,
                ),
                name="activity_valid",
            ),
            models.CheckConstraint(
                condition=Q(energy_kcal=None, energy_source="", energy_kind="")
                | (
                    Q(
                        energy_kcal__isnull=False,
                        energy_kcal__gt=0,
                        energy_kind__in=EnergyKind.values,
                    )
                    & ~Q(energy_source="")
                ),
                name="activity_energy_origin",
            ),
        ]
