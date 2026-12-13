from datetime import date, timedelta
from io import StringIO

from django.core.management import call_command
from django.test import TestCase

from agenda import servicos
from agenda.models import Barbearia


class GestaoTests(TestCase):
    def setUp(self):
        servicos.cadastrar_barbearia("Barbearia Um", "Dono Um", "um@ex.com", "senha123")
        servicos.cadastrar_barbearia("Barbearia Dois", "Dono Dois", "dois@ex.com", "senha123")
        Barbearia.objects.filter(slug="barbearia-dois").update(
            teste_ate=date.today() - timedelta(days=1))
        call_command("criar_admin", "--email", "Admin@ex.com", "--senha", "admin1234", stdout=StringIO())

    def test_admin_entra_e_ve_todas(self):
        r = self.client.post("/entrar/", {"email": "admin@ex.com", "senha": "admin1234"})
        self.assertRedirects(r, "/gestao/")
        r = self.client.get("/gestao/")
        self.assertContains(r, "Barbearia Um")
        self.assertContains(r, "Barbearia Dois")
        self.assertContains(r, "um@ex.com")
        self.assertNotContains(self.client.get("/gestao/?filtro=vencida"), "Barbearia Um")
        self.assertRedirects(self.client.get("/painel/"), "/gestao/")

    def test_barbeiro_nao_acessa_gestao(self):
        self.client.login(username="um@ex.com", password="senha123")
        self.assertEqual(self.client.get("/gestao/").status_code, 404)
        self.assertEqual(self.client.post(f"/gestao/{Barbearia.objects.first().pk}/estender/").status_code, 404)

    def test_estender_libera_barbearia_vencida(self):
        b = Barbearia.objects.get(slug="barbearia-dois")
        self.assertFalse(b.ativa())
        self.client.login(username="admin@ex.com", password="admin1234")
        self.client.post(f"/gestao/{b.pk}/estender/", {"dias": "30"})
        b.refresh_from_db()
        self.assertEqual(b.pago_ate, date.today() + timedelta(days=30))
        self.assertEqual(b.situacao(), "liberada")
