from django.db import migrations

NAMES = {
    "headache": "Cefaleia",
    "dizziness": "Tontura",
    "blurred_vision": "Visão turva",
    "palpitations": "Palpitações",
    "shortness_of_breath": "Falta de ar",
    "chest_pain": "Dor no peito",
    "weakness": "Fraqueza",
    "nausea": "Náusea",
    "fainting": "Desmaio",
    "fatigue": "Cansaço",
}


def load_catalog(apps, schema_editor):
    symptom = apps.get_model("glucose", "Symptom")
    for code, name in NAMES.items():
        symptom.objects.using(schema_editor.connection.alias).get_or_create(
            code="bp_" + code,
            defaults={
                "name": name,
                "active": True,
                "applicable_domains": ["blood_pressure"],
            },
        )


class Migration(migrations.Migration):
    dependencies = [("blood_pressure", "0001_initial")]
    operations = [migrations.RunPython(load_catalog, migrations.RunPython.noop)]
