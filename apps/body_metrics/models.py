from django.db import models


class WeightGoal(models.Model):
    profile = models.ForeignKey("accounts.HealthProfile", on_delete=models.PROTECT)
    type = models.CharField(max_length=12)
    starting_weight = models.DecimalField(max_digits=7, decimal_places=3)
    target_weight = models.DecimalField(max_digits=7, decimal_places=3)
    start_date = models.DateField()
    target_date = models.DateField(null=True)
    status = models.CharField(max_length=12, default="active")
    completed_at = models.DateTimeField(null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(starting_weight__gt=0, target_weight__gt=0),
                name="positive_weight_goal",
            ),
            models.UniqueConstraint(
                fields=["profile"],
                condition=models.Q(status="active"),
                name="one_active_weight_goal",
            ),
        ]


class Reading(models.Model):
    profile = models.ForeignKey("accounts.HealthProfile", on_delete=models.PROTECT)
    measured_at = models.DateTimeField("Data e hora")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True
        indexes = [models.Index(fields=["profile", "-measured_at", "-id"])]


class WeightRecord(Reading):
    weight_kg = models.DecimalField("Peso (kg)", max_digits=7, decimal_places=3)
    condition = models.CharField("Condição da pesagem", max_length=120)

    class Meta(Reading.Meta):
        constraints = [
            models.CheckConstraint(
                condition=models.Q(weight_kg__gt=0) & ~models.Q(condition=""),
                name="weight_valid",
            )
        ]


def optional(label: str) -> models.DecimalField:
    return models.DecimalField(
        label, max_digits=7, decimal_places=3, blank=True, null=True
    )


def positive(fields: list[str]) -> models.Q:
    result = models.Q()
    for field in fields:
        result &= models.Q(**{field + "__gt": 0})
    return result


def populated(fields: list[str]) -> models.Q:
    return ~models.Q(**{field: None for field in fields})


LENGTHS = ["abdominal_cm", "waist_cm", "hip_cm", "arm_cm", "chest_cm", "thigh_cm"]
COMPOSITION = ["body_fat_pct", "lean_mass_kg", "muscle_mass_kg", "water_pct"]


class BodyMeasurement(Reading):
    abdominal_cm = optional("Abdômen (cm)")
    waist_cm = optional("Cintura (cm)")
    hip_cm = optional("Quadril (cm)")
    arm_cm = optional("Braço (cm)")
    chest_cm = optional("Tórax (cm)")
    thigh_cm = optional("Coxa (cm)")

    class Meta(Reading.Meta):
        constraints = [
            models.CheckConstraint(
                condition=positive(LENGTHS) & populated(LENGTHS), name="lengths_valid"
            )
        ]


class BodyComposition(Reading):
    body_fat_pct = optional("Gordura corporal (%)")
    lean_mass_kg = optional("Massa magra (kg)")
    muscle_mass_kg = optional("Massa muscular (kg)")
    water_pct = optional("Água corporal (%)")
    visceral_fat = optional("Gordura visceral")
    visceral_unit = models.CharField(max_length=24, null=True, blank=True)
    method = models.CharField("Método", max_length=100, blank=True)
    device = models.CharField("Dispositivo", max_length=100, blank=True)

    class Meta(Reading.Meta):
        constraints = [
            models.CheckConstraint(
                condition=populated(COMPOSITION)
                & positive(["lean_mass_kg", "muscle_mass_kg"])
                & models.Q(
                    body_fat_pct__range=(0, 100),
                    water_pct__range=(0, 100),
                    visceral_fat=None,
                    visceral_unit=None,
                ),
                name="composition_valid",
            )
        ]


class WeighingSchedule(models.Model):
    profile = models.OneToOneField("accounts.HealthProfile", on_delete=models.PROTECT)
    target_days_per_week = models.PositiveSmallIntegerField("Dias por semana")
    active = models.BooleanField("Usar meta de frequência", default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(target_days_per_week__range=(1, 7)),
                name="weekly_frequency_valid",
            )
        ]
