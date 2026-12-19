from django.db import models
from django.db.models import F, Q
from django.utils import timezone

PROFILE = "accounts.HealthProfile"
UNITS = [("g", "g"), ("ml", "mL")]
PERIODS = [("day", "Diário"), ("week", "Semanal"), ("month", "Mensal")]


def amount(label: str, optional=False):
    return models.DecimalField(
        label, max_digits=16, decimal_places=6, null=optional, blank=optional
    )


class Stamped(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class FoodCategory(Stamped):
    code = models.SlugField(unique=True)
    name = models.CharField(max_length=100)

    def __str__(self):
        return self.name


class Nutrient(Stamped):
    code = models.SlugField(unique=True)
    name = models.CharField(max_length=100)
    unit = models.CharField(max_length=12)

    def __str__(self):
        return f"{self.name} ({self.unit})"


class Food(Stamped):
    owner = models.ForeignKey(PROFILE, on_delete=models.PROTECT, null=True)
    category = models.ForeignKey(
        FoodCategory, verbose_name="Categoria", on_delete=models.PROTECT
    )
    name = models.CharField("Nome", max_length=150)
    preparation = models.CharField("Preparo", max_length=150, blank=True)
    source = models.CharField("Fonte", max_length=150)
    source_version = models.CharField("Versão da fonte", max_length=80)
    base_unit = models.CharField("Unidade de referência", choices=UNITS, max_length=2)
    density = amount("Densidade específica (g/mL)", True)
    moderation_status = models.CharField(max_length=16, default="private")
    favorites = models.ManyToManyField(
        PROFILE, related_name="favorite_foods", blank=True
    )

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(density__gt=0, base_unit__in=["g", "ml"])
                & (
                    Q(owner=None, moderation_status="published")
                    | Q(
                        owner__isnull=False,
                        moderation_status__in=[
                            "private",
                            "pending",
                            "approved",
                            "rejected",
                        ],
                    )
                ),
                name="food_scope_valid",
            )
        ]

    def __str__(self):
        return f"{self.name} · {self.preparation} ({self.base_unit}, {self.source_version})"


class FoodNutrient(Stamped):
    food = models.ForeignKey(Food, on_delete=models.PROTECT, related_name="values")
    nutrient = models.ForeignKey(Nutrient, on_delete=models.PROTECT)
    amount_per_100 = amount("Quantidade por 100", True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["food", "nutrient"], name="food_value_unique"
            ),
            models.CheckConstraint(
                condition=Q(amount_per_100__gte=0), name="food_value_valid"
            ),
        ]


class FoodPortion(Stamped):
    food = models.ForeignKey(Food, on_delete=models.PROTECT, related_name="portions")
    label = models.CharField("Medida caseira ou unidade", max_length=50)
    base_quantity = amount("Equivalência na unidade de referência")
    base_unit = models.CharField(max_length=2, choices=UNITS)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["food", "label"], name="food_portion_unique"
            ),
            models.CheckConstraint(
                condition=Q(base_quantity__gt=0, base_unit__in=["g", "ml"]),
                name="food_portion_valid",
            ),
        ]


class MealRecord(Stamped):
    revision = models.PositiveIntegerField(default=1)
    profile = models.ForeignKey(PROFILE, on_delete=models.PROTECT)
    meal_type = models.CharField(
        "Refeição",
        max_length=16,
        choices=[
            ("breakfast", "Café da manhã"),
            ("morning", "Lanche da manhã"),
            ("lunch", "Almoço"),
            ("afternoon", "Lanche da tarde"),
            ("dinner", "Jantar"),
            ("supper", "Ceia"),
            ("other", "Outra"),
        ],
    )
    consumed_at = models.DateTimeField("Data e hora")
    hunger = models.CharField("Fome (opcional)", max_length=80, blank=True)
    satiety = models.CharField("Saciedade (opcional)", max_length=80, blank=True)
    private_photo = models.BinaryField(null=True)

    class Meta:
        indexes = [models.Index(fields=["profile", "-consumed_at", "-id"])]

    def __str__(self):
        return f"{self.get_meal_type_display()} · {timezone.localtime(self.consumed_at):%d/%m/%Y %H:%M:%S} · #{self.pk}"


class Ingredient(Stamped):
    food = models.ForeignKey(Food, verbose_name="Alimento", on_delete=models.PROTECT)
    quantity = amount("Quantidade")
    unit = models.CharField("Unidade", max_length=50)

    class Meta:
        abstract = True
        constraints = [
            models.CheckConstraint(
                condition=Q(quantity__gt=0), name="%(class)s_quantity_positive"
            )
        ]


class MealItem(Ingredient):
    meal = models.ForeignKey(MealRecord, on_delete=models.PROTECT, related_name="items")
    base_quantity = models.DecimalField(max_digits=36, decimal_places=12)
    nutrient_snapshot = models.JSONField()
    source_version = models.CharField(max_length=80)
    revision = models.PositiveIntegerField(default=1)

    class Meta(Ingredient.Meta):
        constraints = Ingredient.Meta.constraints + [
            models.CheckConstraint(
                condition=Q(base_quantity__gt=0), name="meal_base_positive"
            )
        ]


class Recipe(Stamped):
    owner = models.ForeignKey(PROFILE, on_delete=models.PROTECT)
    name = models.CharField("Nome da receita", max_length=120)
    yield_quantity = amount("Rendimento")
    yield_unit = models.CharField("Unidade de rendimento", max_length=40)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(yield_quantity__gt=0), name="recipe_yield_positive"
            )
        ]

    def __str__(self):
        return f"{self.name} · {self.yield_unit}"


class RecipeIngredient(Ingredient):
    recipe = models.ForeignKey(Recipe, on_delete=models.PROTECT, related_name="items")


class MealPlan(Stamped):
    profile = models.ForeignKey(PROFILE, on_delete=models.PROTECT)
    period = models.CharField("Período", choices=PERIODS, max_length=8)
    planned_at = models.DateField("Início do plano")


class MealPlanItem(Ingredient):
    plan = models.ForeignKey(MealPlan, on_delete=models.PROTECT, related_name="items")
    food = models.ForeignKey(Food, null=True, blank=True, on_delete=models.PROTECT)
    recipe = models.ForeignKey(Recipe, null=True, blank=True, on_delete=models.PROTECT)

    class Meta(Ingredient.Meta):
        constraints = Ingredient.Meta.constraints + [
            models.CheckConstraint(
                condition=Q(food=None, recipe__isnull=False)
                | Q(food__isnull=False, recipe=None),
                name="plan_one_source",
            )
        ]


class NutritionGoal(Stamped):
    profile = models.ForeignKey(PROFILE, on_delete=models.PROTECT)
    nutrient = models.ForeignKey(
        Nutrient, verbose_name="Nutriente", on_delete=models.PROTECT
    )
    lower = amount("Limite inferior")
    upper = amount("Limite superior")
    unit = models.CharField(max_length=12)
    effective_from = models.DateField("Início")
    effective_until = models.DateField("Fim", null=True, blank=True)
    professional = models.ForeignKey(
        "accounts.CustomUser", null=True, on_delete=models.PROTECT
    )

    class Meta:
        indexes = [models.Index(fields=["profile", "nutrient", "effective_from"])]
        constraints = [
            models.CheckConstraint(
                condition=Q(lower__gte=0, upper__gte=F("lower"))
                & (
                    Q(effective_until=None)
                    | Q(effective_until__gte=F("effective_from"))
                ),
                name="nutrition_goal_valid",
            )
        ]


class Note(Stamped):
    profile = models.ForeignKey(PROFILE, on_delete=models.PROTECT)
    description = models.CharField("Descrição", max_length=250)

    class Meta:
        abstract = True


class DietaryRestriction(Note):
    pass


class FoodAllergy(Note):
    pass


class FoodPreference(Note):
    pass
