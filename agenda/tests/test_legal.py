from django.test import TestCase, override_settings

from agenda.models import Barbearia


class LegalTests(TestCase):
    def test_paginas_abrem_e_estao_linkadas(self):
        self.assertContains(self.client.get("/termos/"), "Termos de uso")
        self.assertContains(self.client.get("/privacidade/"), "LGPD")
        self.assertContains(self.client.get("/"), "/privacidade/")
        self.assertContains(self.client.get("/cadastro/"), "/termos/")

    def test_cadastro_exige_aceite_e_registra_data(self):
        dados = {"barbearia": "Barbearia Um", "nome": "Dono Um", "email": "um@teste.com", "senha": "senha1234"}
        self.assertContains(self.client.post("/cadastro/", dados), "aceite os termos")
        self.assertFalse(Barbearia.objects.exists())
        self.client.post("/cadastro/", {**dados, "aceito": "on"})
        self.assertIsNotNone(Barbearia.objects.get().termos_aceitos_em)

    @override_settings(SITE_DOMINIO="exemplo.com", ALLOWED_HOSTS=[".exemplo.com"])
    def test_privacidade_no_subdominio(self):
        self.assertContains(self.client.get("/privacidade/", HTTP_HOST="ze.exemplo.com"), "LGPD")
