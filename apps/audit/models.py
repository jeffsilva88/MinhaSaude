from django.db import models


class AuditLog(models.Model):
    actor = models.ForeignKey("accounts.CustomUser", on_delete=models.PROTECT)
    profile = models.ForeignKey(
        "accounts.HealthProfile", null=True, on_delete=models.PROTECT
    )
    entity = models.CharField(max_length=80)
    object_id = models.PositiveBigIntegerField()
    operation = models.CharField(max_length=32)
    protected_event = models.BinaryField()
    occurred_at = models.DateTimeField()

    class Meta:
        indexes = [models.Index(fields=["profile", "-occurred_at"])]
