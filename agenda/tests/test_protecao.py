import logging
from datetime import datetime
from unittest import mock

from django.core import mail
from django.test import TestCase, override_settings

from agenda import protecao, servicos
from agenda.models import Barbearia

AGORA = datetime(2030, 1, 7, 10, 0)


class SaudeTests(TestCase):
    def test_saude(self):
        r = self.client.get("/saude/")
        self.assertEqual((r.status_code, r.content), (200, b"ok"))


@override_settings(LIMITE_TENTATIVAS=True)
class LimiteTests(TestCase):
    def setUp(self):
        from django.core.cache import cache
        cache.clear()
        servicos.cadastrar_barbearia("Barbearia do Zé", "José Silva", "ze@ex.com", "senha123")

    def test_login_trava_depois_de_10_erros(self):
        for _ in range(10):
            self.assertContains(self.client.post("/entrar/", {"email": "ze@ex.com", "senha": "errada"}), "incorretos")
        r = self.client.post("/entrar/", {"email": "ze@ex.com", "senha": "senha123"})
        self.assertEqual(r.status_code, 429)
        self.assertContains(r, "Muitas tentativas", status_code=429)

    def test_ip_de_outro_cliente_nao_e_afetado(self):
        for _ in range(10):
            self.client.post("/entrar/", {"email": "ze@ex.com", "senha": "errada"},
                             REMOTE_ADDR="127.0.0.1", HTTP_X_FORWARDED_FOR="1.1.1.1")
        r = self.client.post("/entrar/", {"email": "ze@ex.com", "senha": "senha123"},
                             REMOTE_ADDR="127.0.0.1", HTTP_X_FORWARDED_FOR="2.2.2.2")
        self.assertRedirects(r, "/painel/", fetch_redirect_response=False)

    def test_x_forwarded_for_so_vale_vindo_do_proxy(self):
        req = mock.Mock(META={"REMOTE_ADDR": "9.9.9.9", "HTTP_X_FORWARDED_FOR": "1.1.1.1"})
        self.assertEqual(protecao.ip(req), "9.9.9.9")

    def test_recuperar_senha_trava(self):
        for _ in range(5):
            self.client.post("/senha/", {"email": "ze@ex.com"})
        self.assertEqual(self.client.post("/senha/", {"email": "ze@ex.com"}).status_code, 429)


class AvisoTests(TestCase):
    def setUp(self):
        servicos.cadastrar_barbearia("Barbearia do Zé", "José Silva", "ze@ex.com", "senha123")
        self.b = Barbearia.objects.get()

    def marcar(self):
        dados = {"nome": "Cliente Teste", "telefone": "91988887777", "barbeiro": self.b.barbeiros.get().pk,
                 "servico": self.b.servicos.first().pk, "dia": "2030-01-08", "hora": "10:00"}
        with mock.patch.object(servicos, "agora", return_value=AGORA), \
                self.captureOnCommitCallbacks(execute=True):
            return self.client.post(f"/b/{self.b.slug}/", dados)

    def test_barbeiro_recebe_email_do_agendamento_online(self):
        self.assertContains(self.marcar(), "marcado")
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ["ze@ex.com"])
        self.assertIn("Cliente Teste", mail.outbox[0].subject)
        self.assertIn("(91) 98888-7777", mail.outbox[0].body)

    def test_barbeiro_pode_desligar_o_aviso(self):
        Barbearia.objects.update(avisar_email=False)
        self.marcar()
        self.assertEqual(len(mail.outbox), 0)

    @override_settings(ADMINS=[("Admin", "admin@ex.com")], DEBUG=False)
    def test_erro_no_servidor_avisa_o_admin(self):
        logging.getLogger("django.request").error("Erro de teste", extra={"status_code": 500})
        self.assertTrue(any("admin@ex.com" in m.to for m in mail.outbox))
