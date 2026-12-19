from django.db import models
from django.db.models import Q


class Condition(models.TextChoices):
    FASTING = "fasting", "Jejum"
    BEFORE = "before", "Pré-prandial"
    AFTER = "after", "Pós-prandial"
    RANDOM = "random", "Casual"
    WAKING = "waking", "Ao acordar"
    BEDTIME = "bedtime", "Antes de dormir"


class Source(models.TextChoices):
    METER = "meter", "Glicosímetro"
    SENSOR = "sensor", "Sensor (leitura manual)"
    LAB = "lab", "Laboratório"


class Timestamped(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class GlucoseHealthProfile(Timestamped):
    profile = models.OneToOneField("accounts.HealthProfile", on_delete=models.PROTECT)
    diabetes_type = models.CharField(max_length=60, null=True, blank=True)
    diagnosis_date = models.DateField(
        "Data do diagnóstico informado", null=True, blank=True
    )
    uses_insulin = models.BooleanField(
        "Uso de insulina informado", null=True, blank=True
    )
    clinical_context = models.TextField(
        "Contexto informado", max_length=500, blank=True
    )


class Symptom(Timestamped):
    code = models.SlugField(unique=True)
    name = models.CharField(max_length=120)
    active = models.BooleanField(default=False)
    applicable_domains = models.JSONField(default=list)

    def __str__(self):
        return self.name


class GlucoseRecord(Timestamped):
    meal = models.ForeignKey(
        "nutrition.MealRecord",
        on_delete=models.PROTECT,
        verbose_name="Refeição vinculada",
        null=True,
        blank=True,
        related_name="glucose_records",
    )

    @property
    def post_meal_minutes(self):
        if not self.meal_id:
            return None
        from .integrations import minutes_after_meal

        return minutes_after_meal(
            self.profile_id,
            self.measured_at,
            (self.meal.profile_id, self.meal.consumed_at),
        )

    profile = models.ForeignKey("accounts.HealthProfile", on_delete=models.PROTECT)
    glucose_value = models.DecimalField(
        "Glicemia (mg/dL)", max_digits=7, decimal_places=2
    )
    measured_at = models.DateTimeField("Data e hora")
    measurement_date = models.DateField(editable=False)
    condition = models.CharField("Condição", choices=Condition, max_length=12)
    source = models.CharField("Origem", choices=Source, max_length=12)
    fasting_hours = models.DecimalField(
        "Horas de jejum", max_digits=6, decimal_places=2, null=True, blank=True
    )
    symptoms = models.ManyToManyField(
        Symptom, verbose_name="Sintomas informados", blank=True
    )

    class Meta:
        indexes = [models.Index(fields=["profile", "-measured_at"])]
        constraints = [
            models.CheckConstraint(
                condition=Q(condition="after", meal__isnull=False)
                | (~Q(condition="after") & Q(meal=None)),
                name="glucose_meal_required",
            ),
            models.UniqueConstraint(
                fields=["profile", "measurement_date"], name="glucose_daily_simulation"
            ),
            models.CheckConstraint(
                condition=Q(
                    glucose_value__gt=0,
                    condition__in=Condition.values,
                    source__in=Source.values,
                ),
                name="glucose_valid",
            ),
            models.CheckConstraint(
                condition=Q(
                    condition="fasting",
                    fasting_hours__isnull=False,
                    fasting_hours__gt=0,
                )
                | (~Q(condition="fasting") & Q(fasting_hours=None)),
                name="glucose_fasting",
            ),
        ]


class GlucoseTarget(Timestamped):
    profile = models.ForeignKey("accounts.HealthProfile", on_delete=models.PROTECT)
    professional = models.ForeignKey("accounts.CustomUser", on_delete=models.PROTECT)
    condition = models.CharField(max_length=12, choices=Condition)
    lower_limit = models.DecimalField(max_digits=7, decimal_places=2)
    upper_limit = models.DecimalField(max_digits=7, decimal_places=2)
    reference_source = models.CharField(max_length=255)
    effective_from = models.DateField()
    effective_until = models.DateField(null=True, blank=True)

    class Meta:
        indexes = [models.Index(fields=["profile", "condition", "effective_from"])]
        constraints = [
            models.CheckConstraint(
                condition=Q(
                    lower_limit__gt=0,
                    upper_limit__gte=models.F("lower_limit"),
                    condition__in=Condition.values,
                )
                & ~Q(reference_source="")
                & (
                    Q(effective_until=None)
                    | Q(effective_until__gte=models.F("effective_from"))
                ),
                name="glucose_target_valid",
            )
        ]
