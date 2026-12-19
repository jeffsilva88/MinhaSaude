from django.db import models


class HydrationRecord(models.Model):
    profile = models.ForeignKey("accounts.HealthProfile", on_delete=models.PROTECT)
    volume_ml = models.DecimalField("Volume (mL)", max_digits=12, decimal_places=3)
    consumed_at = models.DateTimeField("Data e hora do consumo")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [models.Index(fields=["profile", "-consumed_at", "-id"])]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(volume_ml__gt=0), name="hydration_positive_volume"
            )
        ]


class HydrationReminder(models.Model):
    profile = models.OneToOneField("accounts.HealthProfile", on_delete=models.PROTECT)
    local_time = models.TimeField("Horário diário")
    enabled = models.BooleanField("Exibir lembrete diário na aplicação", default=False)
    dismissed_on = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
