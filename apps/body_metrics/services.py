from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.http import Http404
from django.shortcuts import get_object_or_404

from apps.accounts.models import CustomUser, HealthProfile
from apps.accounts.services import ordinary
from apps.audit import services as audit

from .forms import FORMS, EntryForm

TITLES = {
    "weight": "Pesagem",
    "measurements": "Medidas corporais",
    "composition": "Composição corporal",
    "schedule": "Frequência semanal",
}


def entry(profile: HealthProfile, kind: str, pk: int | None, lock: bool = False):
    if kind not in FORMS or (kind == "schedule" and pk is not None):
        raise Http404
    model = FORMS[kind]._meta.model
    query = model.objects.filter(profile=profile)
    if lock:
        query = query.select_for_update()
    if pk is not None:
        return get_object_or_404(query, pk=pk)
    if kind == "schedule":
        return query.first() or model(profile=profile)
    return model(profile=profile)


def snapshot(form: EntryForm) -> dict:
    return {
        str(form.fields[name].label): getattr(form.instance, name)
        for name in form._meta.fields
    }


@transaction.atomic
def submit(actor: CustomUser, kind: str, pk: int | None, data) -> EntryForm:
    if not ordinary(actor):
        raise PermissionDenied
    profile = get_object_or_404(HealthProfile.objects.select_for_update(), user=actor)
    obj = entry(profile, kind, pk, True)
    form = FORMS[kind](data, instance=obj)
    before = snapshot(form) if obj.pk else {}
    if form.is_valid():
        after = snapshot(form)
        if before == after:
            form.add_error(None, "Nenhuma alteração informada.")
        else:
            form.save()
            audit.record(
                actor,
                profile,
                obj._meta.model_name,
                obj.pk,
                "correct" if before else "create",
                before,
                after,
                form.cleaned_data.get("reason", TITLES[kind] + " · Registro inicial"),
            )
    return form
