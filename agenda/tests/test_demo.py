from django.core.management import call_command
from django.test import TestCase

from agenda.models import Barbearia


class DemoTests(TestCase):
    def test_cria_e_recria_demo(self):
        call_command("criar_demo", "--nome", "Barbearia do Zé", "--email", "demo@ex.com", stdout=open("/dev/null", "w"))
        call_command("criar_demo", "--nome", "Barbearia do Zé", "--email", "demo@ex.com", stdout=open("/dev/null", "w"))
        b = Barbearia.objects.get()
        self.assertGreater(b.agendamentos.count(), 100)
        self.assertTrue(b.ativa())
        self.assertTrue(self.client.login(username="demo@ex.com", password="demo1234"))
        self.assertEqual(self.client.get("/painel/relatorio/").status_code, 200)

    def test_se_nao_existir_preserva_a_demo(self):
        call_command("criar_demo", "--email", "demo@ex.com", stdout=open("/dev/null", "w"))
        primeiro = Barbearia.objects.get().pk
        call_command("criar_demo", "--email", "demo@ex.com", "--se-nao-existir", stdout=open("/dev/null", "w"))
        self.assertEqual(Barbearia.objects.get().pk, primeiro)
