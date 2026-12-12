"""Cobrança mensal das barbearias pelo Mercado Pago (assinaturas / preapproval).

Variáveis de ambiente:
  MP_ACCESS_TOKEN     token de produção (ou de teste) da sua conta do Mercado Pago
  MP_WEBHOOK_SECRET   assinatura secreta das notificações (Suas integrações → Webhooks)
  PLANO_VALOR         valor mensal em reais (padrão 39.90)

Fluxo: o barbeiro clica em Assinar → criamos a assinatura no Mercado Pago e mandamos ele para a
página de pagamento → o Mercado Pago avisa no webhook a cada mudança e a cada cobrança paga →
sempre consultamos a API de novo (nunca confiamos só no corpo do aviso) e liberamos o acesso.
"""
import hashlib
import hmac
import json
import logging
import os
import urllib.error
import urllib.request
from datetime import date, timedelta
from decimal import Decimal

from django.db import transaction

from .models import Barbearia
from .validacao import RegraNegocio

log = logging.getLogger(__name__)

API = "https://api.mercadopago.com"
DIAS_POR_PAGAMENTO = 33  # um mês + 3 dias de folga para a próxima cobrança cair


def valor_plano():
    return Decimal(os.environ.get("PLANO_VALOR", "39.90")).quantize(Decimal("0.01"))


def configurado():
    return bool(os.environ.get("MP_ACCESS_TOKEN"))


def _api(metodo, caminho, corpo=None):
    token = os.environ.get("MP_ACCESS_TOKEN")
    if not token:
        raise RegraNegocio("Pagamento ainda não configurado no servidor.")
    dados = json.dumps(corpo).encode() if corpo is not None else None
    req = urllib.request.Request(API + caminho, data=dados, method=metodo, headers={
        "Authorization": f"Bearer {token}", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            return json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        log.error("Mercado Pago %s %s respondeu %s: %s", metodo, caminho, e.code, e.read()[:500])
        raise RegraNegocio("O Mercado Pago não aceitou o pedido. Tente de novo em alguns minutos.") from e
    except (urllib.error.URLError, TimeoutError) as e:
        log.error("Mercado Pago fora do ar: %s", e)
        raise RegraNegocio("Não foi possível falar com o Mercado Pago agora. Tente de novo.") from e


def criar_assinatura(barbearia, email, url_retorno):
    """Cria a assinatura mensal e devolve o link da página de pagamento do Mercado Pago."""
    resp = _api("POST", "/preapproval", {
        "reason": f"BarberManager - {barbearia.nome}",
        "external_reference": str(barbearia.pk),
        "payer_email": email,
        "back_url": url_retorno,
        "status": "pending",
        "auto_recurring": {
            "frequency": 1,
            "frequency_type": "months",
            "transaction_amount": float(valor_plano()),
            "currency_id": "BRL",
        },
    })
    barbearia.mp_assinatura_id = resp["id"]
    barbearia.mp_status = resp.get("status", "pending")
    barbearia.save(update_fields=["mp_assinatura_id", "mp_status"])
    return resp["init_point"]


def cancelar_assinatura(barbearia):
    """Cancela as próximas cobranças; o acesso continua até o fim do período já pago."""
    if not barbearia.mp_assinatura_id:
        raise RegraNegocio("Não há assinatura para cancelar.")
    _api("PUT", f"/preapproval/{barbearia.mp_assinatura_id}", {"status": "cancelled"})
    barbearia.mp_status = "cancelled"
    barbearia.save(update_fields=["mp_status"])


def _estender(barbearia, hoje=None):
    novo = (hoje or date.today()) + timedelta(days=DIAS_POR_PAGAMENTO)
    if not barbearia.pago_ate or barbearia.pago_ate < novo:
        barbearia.pago_ate = novo


@transaction.atomic
def sincronizar_assinatura(preapproval_id):
    """Busca a assinatura no Mercado Pago e atualiza a barbearia dona dela."""
    dados = _api("GET", f"/preapproval/{preapproval_id}")
    ref = str(dados.get("external_reference") or "")
    b = Barbearia.objects.select_for_update().filter(pk=int(ref) if ref.isdigit() else -1).first()
    if not b:
        log.warning("Assinatura %s sem barbearia (ref=%r)", preapproval_id, ref)
        return None
    b.mp_assinatura_id = dados["id"]
    b.mp_status = dados.get("status", "")
    if b.mp_status == "authorized":
        _estender(b)
    b.save(update_fields=["mp_assinatura_id", "mp_status", "pago_ate"])
    return b


@transaction.atomic
def registrar_cobranca(pagamento_id):
    """Uma cobrança mensal foi processada: se aprovada, libera mais um mês."""
    dados = _api("GET", f"/authorized_payments/{pagamento_id}")
    b = Barbearia.objects.select_for_update().filter(mp_assinatura_id=dados.get("preapproval_id") or "-").first()
    if not b:
        log.warning("Cobrança %s sem barbearia", pagamento_id)
        return None
    pago = (dados.get("payment") or {}).get("status") == "approved" or dados.get("status") == "processed"
    if pago:
        _estender(b)
        b.save(update_fields=["pago_ate"])
    return b


def assinatura_valida(cabecalho, request_id, data_id):
    """Confere o x-signature que o Mercado Pago manda em cada aviso.

    Sem MP_WEBHOOK_SECRET configurado, aceita (os dados são sempre consultados na API de novo).
    """
    segredo = os.environ.get("MP_WEBHOOK_SECRET")
    if not segredo:
        return True
    partes = dict(p.strip().split("=", 1) for p in (cabecalho or "").split(",") if "=" in p)
    ts, v1 = partes.get("ts"), partes.get("v1")
    if not ts or not v1:
        return False
    manifesto = f"id:{str(data_id).lower()};request-id:{request_id};ts:{ts};"
    esperado = hmac.new(segredo.encode(), manifesto.encode(), hashlib.sha256).hexdigest()
    return hmac.compare_digest(esperado, v1)
