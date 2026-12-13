"""Cria (ou atualiza a senha de) o usuário dono da plataforma, que acessa /gestao/.

    python manage.py criar_admin --email voce@exemplo.com
"""
import getpass

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = "Cria o usuário administrador da plataforma (painel /gestao/)."

    def add_arguments(self, parser):
        parser.add_argument("--email", required=True)
        parser.add_argument("--senha", help="Se não informar, o comando pergunta.")

    def handle(self, *args, **o):
        email = o["email"].strip().lower()
        senha = o["senha"] or getpass.getpass("Senha: ")
        if len(senha) < 8:
            raise CommandError("A senha precisa ter pelo menos 8 caracteres.")
        u, novo = User.objects.get_or_create(username=email, defaults={"email": email})
        if hasattr(u, "perfil"):
            raise CommandError("Esse e-mail já é de uma barbearia. Use outro e-mail para o administrador.")
        u.email, u.is_staff, u.is_superuser = email, True, True
        u.set_password(senha)
        u.save()
        self.stdout.write(self.style.SUCCESS(f"Administrador {'criado' if novo else 'atualizado'}: {email}. Entre e acesse /gestao/."))
