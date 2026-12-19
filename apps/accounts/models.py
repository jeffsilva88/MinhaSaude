from django.contrib.auth.models import AbstractUser
from django.db import models
from django.db.models.functions import Lower, Trim


class CustomUser(AbstractUser):
    professional_verified = models.BooleanField(default=False)

    class Role(models.TextChoices):
        USER = "user", "Usuário"
        ADMIN = "admin", "Administrador de contas"
        PROFESSIONAL = "professional", "Profissional"

    first_name = None
    last_name = None
    full_name = models.CharField("nome completo", max_length=255)
    email = models.EmailField("e-mail", unique=True)
    role = models.CharField("papel", max_length=16, choices=Role, default=Role.USER)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    REQUIRED_FIELDS = ["email", "full_name"]

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(role__in=["user", "admin", "professional"]),
                name="accounts_valid_role",
            ),
            models.CheckConstraint(
                condition=~models.Q(email="")
                & ~models.Q(username="")
                & ~models.Q(full_name=""),
                name="accounts_required_fields",
            ),
            models.UniqueConstraint(Lower(Trim("email")), name="accounts_email_ci"),
            models.UniqueConstraint(
                Lower(Trim("username")), name="accounts_username_ci"
            ),
        ]

    def save(self, *args, **kwargs):
        self.username = self.normalize_username(self.username).strip().lower()
        self.email = self.email.strip().lower()
        self.full_name = self.full_name.strip()
        super().save(*args, **kwargs)

    def get_full_name(self) -> str:
        return self.full_name

    def get_short_name(self) -> str:
        return self.full_name.split(" ", 1)[0]


class AttemptWindow(models.Model):
    key = models.CharField(primary_key=True, max_length=64)
    started_at = models.DateTimeField(db_index=True)
    attempts = models.PositiveIntegerField(default=0)


class PasswordReset(models.Model):
    user = models.OneToOneField(CustomUser, on_delete=models.CASCADE)
    issued_by = models.ForeignKey(
        CustomUser, on_delete=models.PROTECT, related_name="+"
    )
    digest = models.CharField(max_length=64, unique=True)
    issued_at = models.DateTimeField(auto_now=True)
    expires_at = models.DateTimeField()
    used_at = models.DateTimeField(null=True)


class ProfessionalGrant(models.Model):
    owner = models.ForeignKey(
        CustomUser, on_delete=models.PROTECT, related_name="grants"
    )
    professional = models.ForeignKey(
        CustomUser, on_delete=models.PROTECT, related_name="received_grants"
    )
    scope = models.CharField(max_length=40)
    granted_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    revoked_at = models.DateTimeField(null=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=~models.Q(owner=models.F("professional")),
                name="grant_distinct_users",
            ),
            models.CheckConstraint(
                condition=models.Q(expires_at__gt=models.F("granted_at")),
                name="grant_valid_period",
            ),
            models.UniqueConstraint(
                fields=["owner", "professional", "scope"],
                condition=models.Q(revoked_at=None),
                name="grant_unrevoked",
            ),
        ]


class HealthProfile(models.Model):
    user = models.OneToOneField(
        CustomUser, on_delete=models.PROTECT, related_name="health_profile"
    )
    birth_date = models.DateField("Data de nascimento")
    height_cm = models.DecimalField("Altura (cm)", max_digits=6, decimal_places=2)
    initial_weight_kg = models.DecimalField(
        "Peso inicial (kg)", max_digits=7, decimal_places=3
    )
    health_goals = models.TextField("Objetivos", max_length=1500)
    timezone = models.CharField("Fuso horário", max_length=64, default="America/Manaus")
    recovery_digest = models.CharField(max_length=64)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(height_cm__gt=0, initial_weight_kg__gt=0),
                name="profile_positive",
            )
        ]


class DeletionRequest(models.Model):
    user = models.ForeignKey(CustomUser, on_delete=models.PROTECT)
    status = models.CharField(max_length=16, default="pending")
    requested_at = models.DateTimeField(auto_now_add=True)
    resolved_at = models.DateTimeField(null=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["user"],
                condition=models.Q(status="pending"),
                name="single_pending_deletion",
            )
        ]
