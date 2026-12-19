from getpass import getpass

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.accounts.forms import RegistrationForm
from apps.accounts.models import CustomUser


class Command(BaseCommand):
    help = "Cria uma conta de administração sem privilégios de superusuário."

    @transaction.atomic
    def handle(self, *args, **options):
        form = RegistrationForm(
            {
                "username": input("Usuário: "),
                "full_name": input("Nome completo: "),
                "email": input("E-mail: "),
                "password1": getpass("Senha: "),
                "password2": getpass("Repita a senha: "),
            }
        )
        if not form.is_valid():
            raise CommandError(form.errors.as_text())
        user = form.save(commit=False)
        user.role = CustomUser.Role.ADMIN
        user.save(force_insert=True)
        self.stdout.write("Conta administrativa criada.")
