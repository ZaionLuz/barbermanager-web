"""Percorre o site de ponta a ponta: cadastro, painel e agendamento pelo link público."""
from datetime import datetime
from unittest import mock

from django.test import TestCase

AGORA = datetime(2030, 1, 7, 10, 0)


class TelasTest(TestCase):
    def setUp(self):
        p = mock.patch("agenda.servicos.agora", return_value=AGORA)
        p.start()
        self.addCleanup(p.stop)

    def test_paginas_abertas_e_painel_protegido(self):
        self.assertContains(self.client.get("/"), "Criar minha barbearia")
        self.assertEqual(self.client.get("/entrar/").status_code, 200)
        self.assertEqual(self.client.get("/cadastro/").status_code, 200)
        self.assertRedirects(self.client.get("/painel/"), "/entrar/?next=/painel/")
        self.assertEqual(self.client.get("/b/nao-existe/").status_code, 404)

    def test_login(self):
        self.client.post("/cadastro/", {"barbearia": "Barbearia Um", "nome": "Dono Um", "email": "um@teste.com", "senha": "senha1234", "aceito": "on"})
        self.client.post("/sair/")
        self.assertContains(self.client.post("/entrar/", {"email": "um@teste.com", "senha": "errada"}), "E-mail ou senha incorretos")
        self.assertRedirects(self.client.post("/entrar/", {"email": "UM@teste.com", "senha": "senha1234", "aceito": "on"}), "/painel/")

    def test_fluxo_completo(self):
        r = self.client.post("/cadastro/", {"barbearia": "Barbearia Fluxo", "nome": "Dono Fluxo",
                                            "email": "fluxo@teste.com", "senha": "senha1234", "aceito": "on"})
        self.assertRedirects(r, "/painel/?bemvindo=1")
        for tela in ["/painel/", "/painel/?dia=2030-01-08", "/painel/clientes/", "/painel/barbeiros/",
                     "/painel/servicos/", "/painel/barbearia/", "/painel/relatorio/"]:
            self.assertEqual(self.client.get(tela).status_code, 200, tela)

        from agenda.models import Barbearia
        loja = Barbearia.objects.get(slug="barbearia-fluxo")
        servico, barbeiro = loja.servicos.get(nome="Corte").pk, loja.barbeiros.get().pk
        url = f"/b/barbearia-fluxo/?servico={servico}&barbeiro={barbeiro}&dia=2030-01-08"
        publico = self.client_class()
        self.assertContains(publico.get(url), ">09:00</a>")
        dados = {"servico": servico, "barbeiro": barbeiro, "dia": "2030-01-08", "hora": "09:00",
                 "nome": "Cliente Online", "telefone": "(11) 97777-6666"}
        self.assertContains(publico.post("/b/barbearia-fluxo/", dados), "Horário marcado")

        painel = self.client.get("/painel/?dia=2030-01-08")
        self.assertContains(painel, "Cliente Online")
        self.assertContains(painel, "marcou online")
        self.assertNotContains(publico.get(url), ">09:00</a>")
        self.assertContains(publico.post("/b/barbearia-fluxo/", {**dados, "nome": "Outra Pessoa", "telefone": "11966665555"}),
                            "já tem um atendimento nesse horário")

    def test_uma_barbearia_nao_mexe_na_outra(self):
        self.client.post("/cadastro/", {"barbearia": "Loja A", "nome": "Dono A", "email": "a@teste.com", "senha": "senha1234", "aceito": "on"})
        from agenda.models import Barbearia
        servico_a = Barbearia.objects.get(slug="loja-a").servicos.first().pk
        outro = self.client_class()
        outro.post("/cadastro/", {"barbearia": "Loja B", "nome": "Dono B", "email": "b@teste.com", "senha": "senha1234", "aceito": "on"})
        r = outro.post(f"/painel/servicos/{servico_a}/excluir/", follow=True)
        self.assertContains(r, "Serviço não encontrado")
        self.assertTrue(Barbearia.objects.get(slug="loja-a").servicos.filter(pk=servico_a).exists())
