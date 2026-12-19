from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.nutrition.models import Food
from apps.nutrition.services import moderate


class Command(BaseCommand):
    help = "Revisar um alimento voluntariamente submetido ao catálogo de simulação."

    @transaction.atomic
    def handle(self, *args, **options):
        if not settings.NUTRITION_SIMULATION:
            raise CommandError("Simulação desativada.")
        for food in Food.objects.filter(
            moderation_status="pending"
        ).select_for_update():
            self.stdout.write(
                repr(
                    (
                        food.pk,
                        food.name,
                        food.preparation,
                        food.source,
                        food.source_version,
                        food.base_unit,
                        food.density,
                    )
                )
            )
            self.stdout.write(
                repr(
                    list(
                        food.values.values_list(
                            "nutrient__name", "nutrient__unit", "amount_per_100"
                        )
                    )
                )
            )
            self.stdout.write(
                repr(list(food.portions.values_list("label", "base_quantity")))
            )
            answer = input(
                "Confira fonte, licença e ausência de dados pessoais. Digite publicar, rejeitar ou Enter para pular. "
            )
            if answer in ("publicar", "rejeitar"):
                moderate(food.pk, answer == "publicar")
