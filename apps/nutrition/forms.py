from decimal import Decimal

from django import forms
from django.db.models import Q
from django.utils import timezone

from core.forms import SimulationForm

from . import models as m
from .calculations import convert
from .photos import sanitized
from .selectors import foods


def number(label, required=True):
    return forms.DecimalField(
        label=label,
        min_value=Decimal("0.000001") if required else 0,
        max_digits=16,
        decimal_places=6,
        required=required,
    )


class FoodForm(SimulationForm):
    class Meta:
        model = m.Food
        fields = [
            "name",
            "category",
            "preparation",
            "base_unit",
            "density",
            "source",
            "source_version",
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.nutrients = list(m.Nutrient.objects.order_by("pk"))
        for nutrient in self.nutrients:
            self.fields["n_" + nutrient.code] = number(str(nutrient), False)

    def clean_density(self):
        value = self.cleaned_data["density"]
        if value is not None and value <= 0:
            raise forms.ValidationError("Informe uma densidade positiva.")
        return value


class PortionForm(SimulationForm):
    base_quantity = number("Equivalência na unidade de referência")

    class Meta:
        model = m.FoodPortion
        fields = ["label", "base_quantity"]

    def clean_label(self):
        label = self.cleaned_data["label"].lower()
        if (
            label in ("g", "ml")
            or self.instance.food.portions.filter(label=label).exists()
        ):
            raise forms.ValidationError("Escolha um nome de medida diferente.")
        return label


class MealForm(SimulationForm):
    photo = forms.FileField(
        label="Foto privada (JPEG ou PNG, até 4 MiB)", required=False
    )

    class Meta:
        model = m.MealRecord
        fields = ["meal_type", "consumed_at", "hunger", "satiety"]
        widgets = {
            "consumed_at": forms.DateTimeInput(
                format="%Y-%m-%dT%H:%M:%S", attrs={"type": "datetime-local", "step": 1}
            )
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if not self.instance.pk:
            self.initial["consumed_at"] = timezone.now().replace(microsecond=0)

    def clean_consumed_at(self):
        value = self.cleaned_data["consumed_at"]
        if (
            value > timezone.now()
            or timezone.localdate(value) < self.instance.profile.birth_date
        ):
            raise forms.ValidationError("Use uma data entre o nascimento e agora.")
        if (
            self.instance.pk
            and self.instance.glucose_records.filter(measured_at__lte=value).exists()
        ):
            raise forms.ValidationError(
                "A refeição precisa continuar anterior à glicemia vinculada."
            )
        return value

    def clean_photo(self):
        upload = self.cleaned_data["photo"]
        return sanitized(upload) if upload else None


class IngredientForm(forms.Form):
    food = forms.ModelChoiceField(label="Alimento", queryset=m.Food.objects.none())
    quantity = number("Quantidade")
    unit = forms.CharField(
        label="Unidade ou medida cadastrada",
        max_length=50,
        widget=forms.TextInput(attrs={"placeholder": "g, mL ou nome da porção"}),
    )

    def __init__(self, *args, profile, plan=False, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["food"].queryset = foods(profile)
        if plan:
            self.fields["food"].required = False
            self.fields["recipe"] = forms.ModelChoiceField(
                label="Ou receita",
                queryset=m.Recipe.objects.filter(owner=profile),
                required=False,
            )

    def clean(self):
        data = super().clean()
        if self.errors:
            return data
        food, recipe = data.get("food"), data.get("recipe")
        if bool(food) == bool(recipe):
            raise forms.ValidationError("Escolha um alimento ou uma receita.")
        data["unit"] = data["unit"].lower()
        if food:
            data["base"] = convert(food, data["quantity"], data["unit"])
        elif data["unit"] != recipe.yield_unit.lower():
            raise forms.ValidationError("Use a unidade de rendimento da receita.")
        return data


Items = forms.formset_factory(
    IngredientForm,
    extra=0,
    min_num=1,
    validate_min=True,
    max_num=100,
    validate_max=True,
    absolute_max=100,
    can_delete=True,
)


class RecipeForm(SimulationForm):
    yield_quantity = number("Rendimento")

    class Meta:
        model = m.Recipe
        fields = ["name", "yield_quantity", "yield_unit"]


class PlanForm(SimulationForm):
    class Meta:
        model = m.MealPlan
        fields = ["period", "planned_at"]
        widgets = {
            "planned_at": forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"})
        }


class GoalForm(SimulationForm):
    class Meta:
        model = m.NutritionGoal
        fields = ["nutrient", "lower", "upper", "effective_from", "effective_until"]
        widgets = {
            field: forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"})
            for field in ("effective_from", "effective_until")
        }

    def clean(self):
        data = super().clean()
        if self.errors:
            return data
        query = m.NutritionGoal.objects.filter(
            profile=self.instance.profile, nutrient=data["nutrient"]
        ).filter(
            Q(effective_until=None) | Q(effective_until__gte=data["effective_from"])
        )
        if data["effective_until"]:
            query = query.filter(effective_from__lte=data["effective_until"])
        if query.exists():
            raise forms.ValidationError(
                "Já existe uma meta deste nutriente nesse período."
            )
        return data


FORMS = {
    "food": FoodForm,
    "portion": PortionForm,
    "meal": MealForm,
    "recipe": RecipeForm,
    "plan": PlanForm,
    "goal": GoalForm,
}
for key, model in [
    ("allergy", m.FoodAllergy),
    ("restriction", m.DietaryRestriction),
    ("preference", m.FoodPreference),
]:
    FORMS[key] = forms.modelform_factory(
        model, form=SimulationForm, fields=["description"]
    )
