from decimal import Decimal

from django.db import models
from django.db.models import F, Q


class Period(models.TextChoices):
    MORNING = "morning", "Manhã"
    NIGHT = "night", "Noite"


class Condition(models.TextChoices):
    REST = "rest", "Repouso"
    WAKING = "waking", "Ao acordar"
    BEDTIME = "bedtime", "Antes de dormir"


class Arm(models.TextChoices):
    LEFT = "left", "Esquerdo"
    RIGHT = "right", "Direito"


class Position(models.TextChoices):
    SITTING = "sitting", "Sentado"
    STANDING = "standing", "Em pé"
    LYING = "lying", "Deitado"


class Source(models.TextChoices):
    DIGITAL = "digital", "Digital"
    MANUAL = "manual", "Manual"
    PROFESSIONAL = "professional", "Profissional"


class Timestamped(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class BloodPressureHealthProfile(Timestamped):
    profile = models.OneToOneField("accounts.HealthProfile", on_delete=models.PROTECT)
    clinical_condition = models.CharField(
        "Condição informada", max_length=160, blank=True
    )
    diagnosis_date = models.DateField(
        "Data do diagnóstico informado", null=True, blank=True
    )
    uses_medication = models.BooleanField(
        "Uso de medicamentos informado", null=True, blank=True
    )
    clinical_context = models.TextField(
        "Contexto informado", max_length=500, blank=True
    )


class BloodPressureRecord(Timestamped):
    profile = models.ForeignKey("accounts.HealthProfile", on_delete=models.PROTECT)
    systolic = models.PositiveIntegerField("Pressão sistólica (mmHg)")
    diastolic = models.PositiveIntegerField("Pressão diastólica (mmHg)")
    heart_rate = models.PositiveIntegerField("Pulso (bpm)")
    measured_at = models.DateTimeField("Data e hora")
    measurement_date = models.DateField(editable=False)
    period = models.CharField("Período", max_length=12, choices=Period)
    condition = models.CharField("Condição", max_length=12, choices=Condition)
    arm = models.CharField("Braço", max_length=8, choices=Arm)
    position = models.CharField("Posição", max_length=12, choices=Position)
    source = models.CharField("Origem", max_length=16, choices=Source)
    symptoms = models.ManyToManyField(
        "glucose.Symptom", verbose_name="Sintomas informados", blank=True
    )

    @property
    def pulse_pressure(self) -> int:
        return self.systolic - self.diastolic

    @property
    def estimated_mean(self) -> Decimal:
        return Decimal(self.systolic + 2 * self.diastolic) / 3

    @property
    def needs_review(self) -> bool:
        return self.systolic <= self.diastolic

    class Meta:
        indexes = [models.Index(fields=["profile", "-measured_at", "-id"])]
        constraints = [
            models.UniqueConstraint(
                fields=["profile", "measurement_date", "period"],
                name="pressure_period_simulation",
            ),
            models.CheckConstraint(
                condition=Q(
                    systolic__gt=0,
                    diastolic__gt=0,
                    heart_rate__gt=0,
                    period__in=Period.values,
                    condition__in=Condition.values,
                    arm__in=Arm.values,
                    position__in=Position.values,
                    source__in=Source.values,
                ),
                name="pressure_valid",
            ),
        ]


class BloodPressureTarget(Timestamped):
    profile = models.ForeignKey("accounts.HealthProfile", on_delete=models.PROTECT)
    professional = models.ForeignKey("accounts.CustomUser", on_delete=models.PROTECT)
    context = models.CharField(max_length=12, choices=Condition)
    systolic_min = models.PositiveIntegerField()
    systolic_max = models.PositiveIntegerField()
    diastolic_min = models.PositiveIntegerField()
    diastolic_max = models.PositiveIntegerField()
    reference_source = models.CharField(max_length=255)
    effective_from = models.DateField()
    effective_until = models.DateField(null=True, blank=True)

    class Meta:
        indexes = [models.Index(fields=["profile", "context", "effective_from"])]
        constraints = [
            models.CheckConstraint(
                condition=Q(
                    context__in=Condition.values,
                    systolic_min__gt=0,
                    diastolic_min__gt=0,
                    systolic_max__gte=F("systolic_min"),
                    diastolic_max__gte=F("diastolic_min"),
                )
                & ~Q(reference_source="")
                & (
                    Q(effective_until=None)
                    | Q(effective_until__gte=F("effective_from"))
                ),
                name="pressure_target_valid",
            )
        ]
