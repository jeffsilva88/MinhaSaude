from decimal import Decimal, localcontext

from django.core.exceptions import ValidationError

from .models import Food


def convert(food: Food, quantity: Decimal, unit: str) -> Decimal:
    if quantity <= 0:
        raise ValidationError("A quantidade deve ser positiva.")
    if unit == food.base_unit:
        value = quantity
    elif unit in ("ml", "g"):
        if not food.density:
            raise ValidationError(
                "Conversão entre g e mL requer densidade deste alimento."
            )
        value = (
            quantity * food.density
            if food.base_unit == "g"
            else quantity / food.density
        )
    else:
        portion = next(
            (
                p
                for p in food.portions.all()
                if p.label == unit and p.base_unit == food.base_unit
            ),
            None,
        )
        if not portion:
            raise ValidationError("Medida sem equivalência para este alimento.")
        value = quantity * portion.base_quantity
    with localcontext() as ctx:
        ctx.prec = 40
        value = value.quantize(Decimal("0.000000000001"))
    if value <= 0:
        raise ValidationError("Quantidade inferior à precisão disponível.")
    return value


def snapshot(food: Food, amount: Decimal) -> dict:
    return {
        "name": food.name,
        "preparation": food.preparation,
        "source": food.source,
        "version": food.source_version,
        "base_unit": food.base_unit,
        "nutrients": {
            v.nutrient.code: {
                "name": v.nutrient.name,
                "unit": v.nutrient.unit,
                "value": str(amount * v.amount_per_100 / 100)
                if v.amount_per_100 is not None
                else None,
            }
            for v in food.values.all()
        },
    }


def totals(snapshots: list[dict]) -> list[dict]:
    nutrients = {}
    for snap in snapshots:
        for code, data in snap["nutrients"].items():
            key = (code, data["unit"])
            row = nutrients.setdefault(
                key,
                dict(
                    code=code,
                    name=data["name"],
                    unit=data["unit"],
                    amount=None,
                    known=0,
                ),
            )
            if data["value"] is not None:
                row["amount"] = (row["amount"] or Decimal(0)) + Decimal(data["value"])
                row["known"] += 1
    for row in nutrients.values():
        row["partial"] = row["known"] < len(snapshots)
    return list(nutrients.values())
