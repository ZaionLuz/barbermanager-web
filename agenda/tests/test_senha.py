import re

from django.core import mail
from django.test import TestCase

from agenda import servicos


class RecuperarSenhaTests(TestCase):
    def setUp(self):
        servicos.cadastrar_barbearia("Barbearia do Zé", "José Silva", "ze@ex.com", "senha123")

    def test_fluxo_completo(self):
        self.assertContains(self.client.get("/entrar/"), "/senha/")
        r = self.client.post("/senha/", {"email": "ZE@ex.com"})
        self.assertRedirects(r, "/senha/enviado/")
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("senha nova", mail.outbox[0].body)
        link = re.search(r"https?://[^/\s]+(/senha/nova/\S+)", mail.outbox[0].body).group(1)
        r = self.client.get(link, follow=True)
        self.assertContains(r, "Criar senha nova")
        r = self.client.post(r.redirect_chain[-1][0], {"new_password1": "OutraSenha!2030",
                                                       "new_password2": "OutraSenha!2030"})
        self.assertRedirects(r, "/senha/pronto/")
        self.assertTrue(self.client.login(username="ze@ex.com", password="OutraSenha!2030"))
        # o mesmo link não funciona de novo
        self.assertContains(self.client.get(link, follow=True), "Link vencido")

    def test_email_desconhecido_nao_revela_nada(self):
        r = self.client.post("/senha/", {"email": "ninguem@ex.com"})
        self.assertRedirects(r, "/senha/enviado/")
        self.assertEqual(len(mail.outbox), 0)
