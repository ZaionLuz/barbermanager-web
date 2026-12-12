from datetime import datetime
from unittest import mock

from django.test import TestCase, override_settings

from agenda import servicos
from agenda.models import Barbearia

AGORA = datetime(2030, 1, 7, 10, 0)


@override_settings(SITE_DOMINIO="exemplo.com", ALLOWED_HOSTS=["exemplo.com", ".exemplo.com", "127.0.0.1"])
class SubdominioTests(TestCase):
    def setUp(self):
        servicos.cadastrar_barbearia("Barbearia do Zé", "José Silva", "ze@ex.com", "senha123")
        self.b = Barbearia.objects.get()

    def test_subdominio_abre_pagina_da_barbearia(self):
        r = self.client.get("/", HTTP_HOST="barbearia-do-ze.exemplo.com")
        self.assertContains(r, "Barbearia do Zé")

    def test_subdominio_desconhecido_da_404(self):
        self.assertEqual(self.client.get("/", HTTP_HOST="nao-existe.exemplo.com").status_code, 404)

    def test_dominio_principal_continua_igual(self):
        self.assertContains(self.client.get("/", HTTP_HOST="exemplo.com"), "Criar minha barbearia")
        self.assertEqual(self.client.get("/painel/", HTTP_HOST="barbearia-do-ze.exemplo.com").status_code, 404)

    def test_agendamento_pelo_subdominio(self):
        barbeiro, servico = self.b.barbeiros.get(), self.b.servicos.first()
        with mock.patch.object(servicos, "agora", return_value=AGORA):
            r = self.client.post("/", {"nome": "Cliente Teste", "telefone": "91988887777",
                                       "barbeiro": barbeiro.pk, "servico": servico.pk,
                                       "dia": "2030-01-08", "hora": "10:00"},
                                 HTTP_HOST="barbearia-do-ze.exemplo.com")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(self.b.agendamentos.count(), 1)

    def test_tls_ok(self):
        ok = lambda d: self.client.get("/tls-ok/", {"domain": d}, HTTP_HOST="127.0.0.1").status_code
        self.assertEqual(ok("barbearia-do-ze.exemplo.com"), 200)
        self.assertEqual(ok("exemplo.com"), 200)
        self.assertEqual(ok("outro.exemplo.com"), 404)
        self.assertEqual(ok("barbearia-do-ze.outrosite.com"), 404)

    def test_slug_reservado(self):
        self.assertEqual(servicos.gerar_slug("www"), "www-2")

    def test_link_no_painel(self):
        self.client.login(username="ze@ex.com", password="senha123")
        r = self.client.get("/painel/barbearia/", HTTP_HOST="exemplo.com")
        self.assertContains(r, "barbearia-do-ze.exemplo.com")
