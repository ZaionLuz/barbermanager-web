"""Cria uma barbearia de demonstração com agenda, clientes e faturamento já preenchidos.

    python manage.py criar_demo --nome "Barbearia do Zé" --email demo@exemplo.com --senha demo1234

Rodar de novo com o mesmo e-mail apaga a demo anterior e cria outra, com datas atualizadas.
"""
import random
from datetime import datetime, timedelta
from decimal import Decimal

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from agenda import servicos
from agenda.models import Agendamento, Barbeiro, Cliente, Servico
from agenda.validacao import RegraNegocio

Status = Agendamento.Status

SERVICOS = [("Corte", "35.00", 30), ("Barba", "25.00", 20), ("Corte + barba", "55.00", 50),
            ("Pezinho", "15.00", 15), ("Sobrancelha", "15.00", 15), ("Luzes", "80.00", 60)]
BARBEIROS = [("Rafael Souza", "Degradê"), ("Lucas Lima", "Barba")]
NOMES = ["João Pedro", "Carlos Eduardo", "Matheus Alves", "Gabriel Costa", "Pedro Henrique", "Lucas Martins",
         "Felipe Rocha", "Bruno Carvalho", "Diego Ferreira", "Thiago Ribeiro", "André Gomes", "Vinícius Araújo",
         "Rodrigo Nunes", "Leonardo Dias", "Gustavo Moreira", "Caio Barbosa", "Eduardo Pinto", "Renan Teixeira",
         "Samuel Freitas", "Henrique Cardoso"]
PESOS = {"Corte": 10, "Barba": 4, "Corte + barba": 7, "Pezinho": 2, "Sobrancelha": 2, "Luzes": 1}


class Command(BaseCommand):
    help = "Cria uma barbearia de demonstração com dados de exemplo."

    def add_arguments(self, parser):
        parser.add_argument("--nome", default="Barbearia Demonstração")
        parser.add_argument("--email", default="demo@barbermanager.com")
        parser.add_argument("--senha", default="demo1234")
        parser.add_argument("--se-nao-existir", action="store_true",
                            help="Não faz nada se o e-mail já tem conta (para rodar a cada deploy sem apagar a demo).")
        parser.add_argument("--dono", default="Zé Barbeiro", help="Nome do dono (vira o primeiro barbeiro)")

    @transaction.atomic
    def handle(self, *args, **o):
        email = o["email"].strip().lower()
        antigo = User.objects.filter(username=email).first()
        if antigo and o["se_nao_existir"]:
            self.stdout.write("Demo já existe; nada a fazer.")
            return
        if antigo:
            b = antigo.perfil.barbearia
            b.agendamentos.all().delete()
            b.delete()
            antigo.delete()
            self.stdout.write("Demo anterior apagada.")
        try:
            b, _ = servicos.cadastrar_barbearia(o["nome"], o["dono"], email, o["senha"])
        except RegraNegocio as e:
            raise CommandError(str(e))

        hoje = servicos.agora().date()
        b.telefone = "91988887777"
        b.pago_ate = hoje + timedelta(days=365)  # demo não trava
        b.save()

        b.servicos.all().delete()
        svcs = [Servico.objects.create(barbearia=b, nome=n, preco=Decimal(p), duracao_minutos=d)
                for n, p, d in SERVICOS]
        barbeiros = list(b.barbeiros.all()) + [
            Barbeiro.objects.create(barbearia=b, nome=n, especialidade=e) for n, e in BARBEIROS]
        rnd = random.Random(42)
        clientes = [Cliente.objects.create(barbearia=b, nome=n, telefone=f"9198{rnd.randint(1000000, 9999999)}")
                    for n in NOMES]

        total = 0
        for delta in range(-28, 8):
            dia = hoje + timedelta(days=delta)
            if not servicos.abre(b, dia):
                continue
            for barbeiro in barbeiros:
                hora = datetime.combine(dia, b.abertura) + timedelta(minutes=rnd.choice([0, 30, 60]))
                fim_dia = datetime.combine(dia, b.fechamento)
                ocupacao = 0.75 if dia.weekday() >= 4 else 0.5  # sexta e sábado mais cheios
                if delta > 0:
                    ocupacao *= 0.6
                while True:
                    s = rnd.choices(svcs, weights=[PESOS[x.nome] for x in svcs])[0]
                    if hora + timedelta(minutes=s.duracao_minutos) > fim_dia:
                        break
                    if rnd.random() < ocupacao:
                        futuro = hora > servicos.agora()
                        status = (Status.AGENDADO if futuro else
                                  Status.CANCELADO if rnd.random() < 0.06 else Status.CONCLUIDO)
                        a = Agendamento(barbearia=b, cliente=rnd.choice(clientes), barbeiro=barbeiro, servico=s,
                                        inicio=hora, status=status, online=rnd.random() < 0.55)
                        a.preencher()
                        a.save()
                        total += 1
                        hora = a.fim + timedelta(minutes=(-a.fim.minute) % 30)  # próximo horário cheio ou meia
                    else:
                        hora += timedelta(minutes=30)

        self.stdout.write(self.style.SUCCESS(
            f"Demo criada: {b.nome} ({total} agendamentos).\n"
            f"  Login: {email}  Senha: {o['senha']}\n"
            f"  Página dos clientes: /b/{b.slug}/ (ou o subdomínio {b.slug}.SEU_DOMINIO)"))
