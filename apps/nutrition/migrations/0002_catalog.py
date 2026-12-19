from django.db import migrations

NUTRIENTS = {
    "energy": ("Energia", "kcal"),
    "carbs": ("Carboidratos", "g"),
    "protein": ("Proteínas", "g"),
    "fat": ("Gorduras totais", "g"),
    "saturated": ("Gorduras saturadas", "g"),
    "trans": ("Gorduras trans", "g"),
    "mono": ("Gorduras monoinsaturadas", "g"),
    "poly": ("Gorduras poli-insaturadas", "g"),
    "fiber": ("Fibras", "g"),
    "sugars": ("Açúcares totais", "g"),
    "added": ("Açúcares adicionados", "g"),
    "sodium": ("Sódio", "mg"),
    "potassium": ("Potássio", "mg"),
    "calcium": ("Cálcio", "mg"),
    "iron": ("Ferro", "mg"),
    "magnesium": ("Magnésio", "mg"),
    "zinc": ("Zinco", "mg"),
    "cholesterol": ("Colesterol", "mg"),
    "vit_a": ("Vitamina A", "µg"),
    "vit_c": ("Vitamina C", "mg"),
    "vit_d": ("Vitamina D", "µg"),
    "vit_b12": ("Vitamina B12", "µg"),
}


def load(apps, schema_editor):
    db = schema_editor.connection.alias
    for code, (name, unit) in NUTRIENTS.items():
        apps.get_model("nutrition", "Nutrient").objects.using(db).get_or_create(
            code=code, defaults={"name": name, "unit": unit}
        )
    for code, name in [
        ("grain", "Cereais"),
        ("fruit", "Frutas"),
        ("vegetable", "Hortaliças"),
        ("beans", "Leguminosas"),
        ("meat", "Carnes e ovos"),
        ("dairy", "Laticínios"),
        ("drink", "Bebidas"),
        ("other", "Outros"),
    ]:
        apps.get_model("nutrition", "FoodCategory").objects.using(db).get_or_create(
            code=code, defaults={"name": name}
        )


class Migration(migrations.Migration):
    dependencies = [("nutrition", "0001_initial")]
    operations = [migrations.RunPython(load, migrations.RunPython.noop)]
