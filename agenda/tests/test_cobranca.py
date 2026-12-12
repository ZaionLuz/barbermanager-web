import hashlib
import hmac
import json
import os
from datetime import date, datetime, timedelta
from unittest import mock

from django.test import TestCase

from agenda import cobranca, servicos
from agenda.models import Barbearia

ENV = {"MP_ACCESS_TOKEN": "TEST-token", "MP_WEBHOOK_SECRET": "segredo"}


def assinar(data_id, request_id="req-1", ts="1700000000"):
    manifesto = f"id:{data_id};request-id:{request_id};ts:{ts};"
    v1 = hmac.new(b"segredo", manifesto.encode(), hashlib.sha256).hexdigest()
    return {"HTTP_X_SIGNATURE": f"ts={ts},v1={v1}", "HTTP_X_REQUEST_ID": request_id}


@mock.patch.dict(os.environ, ENV)
class CobrancaTests(TestCase):
    def setUp(self):
        servicos.cadastrar_barbearia("Barbearia do Zé", "José Silva", "ze@ex.com", "senha123")
        self.b = Barbearia.objects.get()
        self.client.login(username="ze@ex.com", password="senha123")

    def vencer_teste(self):
        Barbearia.objects.update(teste_ate=date.today() - timedelta(days=1))

    def webhook(self, tipo, data_id, **extra):
        return self.client.post("/webhooks/mercadopago/", json.dumps({"type": tipo, "data": {"id": data_id}}),
                                content_type="application/json", **extra)

    def test_conta_nova_tem_14_dias_de_teste(self):
        self.assertEqual(self.b.teste_ate, date.today() + timedelta(days=14))
        self.assertEqual(self.client.get("/painel/").status_code, 200)

    def test_teste_vencido_bloqueia_painel_mas_nao_a_pagina_publica(self):
        self.vencer_teste()
        self.assertRedirects(self.client.get("/painel/"), "/painel/assinatura/")
        self.assertEqual(self.client.get("/painel/assinatura/").status_code, 200)
        self.assertEqual(self.client.get(f"/b/{self.b.slug}/").status_code, 200)

    def test_assinar_cria_assinatura_e_manda_para_o_mercado_pago(self):
        resp = {"id": "pre123", "status": "pending", "init_point": "https://www.mercadopago.com.br/pagar"}
        with mock.patch.object(cobranca, "_api", return_value=resp) as api:
            r = self.client.post("/painel/assinatura/assinar/")
        self.assertRedirects(r, resp["init_point"], fetch_redirect_response=False)
        metodo, caminho, corpo = api.call_args.args
        self.assertEqual((metodo, caminho), ("POST", "/preapproval"))
        self.assertEqual(corpo["external_reference"], str(self.b.pk))
        self.assertEqual(corpo["auto_recurring"]["transaction_amount"], 39.9)
        self.assertTrue(corpo["back_url"].startswith("https://"))
        self.b.refresh_from_db()
        self.assertEqual((self.b.mp_assinatura_id, self.b.mp_status), ("pre123", "pending"))

    def test_webhook_autorizada_libera_acesso(self):
        self.vencer_teste()
        dados = {"id": "pre123", "status": "authorized", "external_reference": str(self.b.pk)}
        with mock.patch.object(cobranca, "_api", return_value=dados):
            r = self.webhook("subscription_preapproval", "pre123", **assinar("pre123"))
        self.assertEqual(r.status_code, 200)
        self.b.refresh_from_db()
        self.assertEqual(self.b.mp_status, "authorized")
        self.assertEqual(self.b.pago_ate, date.today() + timedelta(days=33))
        self.assertEqual(self.client.get("/painel/").status_code, 200)

    def test_cobranca_mensal_aprovada_estende(self):
        Barbearia.objects.update(mp_assinatura_id="pre123", mp_status="authorized", pago_ate=date.today())
        dados = {"preapproval_id": "pre123", "status": "processed", "payment": {"status": "approved"}}
        with mock.patch.object(cobranca, "_api", return_value=dados):
            self.webhook("subscription_authorized_payment", "999", **assinar("999"))
        self.b.refresh_from_db()
        self.assertEqual(self.b.pago_ate, date.today() + timedelta(days=33))

    def test_cobranca_recusada_nao_estende(self):
        Barbearia.objects.update(mp_assinatura_id="pre123", mp_status="authorized", pago_ate=date.today())
        dados = {"preapproval_id": "pre123", "status": "recycling", "payment": {"status": "rejected"}}
        with mock.patch.object(cobranca, "_api", return_value=dados):
            self.webhook("subscription_authorized_payment", "999", **assinar("999"))
        self.b.refresh_from_db()
        self.assertEqual(self.b.pago_ate, date.today())

    def test_webhook_com_assinatura_falsa_e_recusado(self):
        with mock.patch.object(cobranca, "_api") as api:
            r = self.webhook("subscription_preapproval", "pre123",
                             HTTP_X_SIGNATURE="ts=1,v1=errado", HTTP_X_REQUEST_ID="x")
        self.assertEqual(r.status_code, 403)
        api.assert_not_called()

    def test_cancelar(self):
        Barbearia.objects.update(mp_assinatura_id="pre123", mp_status="authorized",
                                 pago_ate=date.today() + timedelta(days=10))
        with mock.patch.object(cobranca, "_api", return_value={}) as api:
            self.client.post("/painel/assinatura/cancelar/")
        self.assertEqual(api.call_args.args[:2], ("PUT", "/preapproval/pre123"))
        self.b.refresh_from_db()
        self.assertEqual(self.b.mp_status, "cancelled")
        self.assertTrue(self.b.ativa())
