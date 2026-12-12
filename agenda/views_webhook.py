"""Avisos do Mercado Pago sobre assinaturas e cobranças."""
from django.http import HttpResponse, HttpResponseBadRequest, HttpResponseForbidden
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
import json

from . import cobranca
from .validacao import RegraNegocio


@csrf_exempt
@require_POST
def mercadopago(request):
    try:
        corpo = json.loads(request.body or b"{}")
    except ValueError:
        corpo = {}
    tipo = corpo.get("type") or request.GET.get("type") or request.GET.get("topic")
    data_id = (corpo.get("data") or {}).get("id") or request.GET.get("data.id") or request.GET.get("id")
    if not tipo or not data_id:
        return HttpResponseBadRequest("faltou type ou data.id")
    if not cobranca.assinatura_valida(request.headers.get("x-signature"),
                                      request.headers.get("x-request-id", ""), data_id):
        return HttpResponseForbidden("assinatura inválida")
    try:
        if tipo in ("subscription_preapproval", "preapproval"):
            cobranca.sincronizar_assinatura(data_id)
        elif tipo == "subscription_authorized_payment":
            cobranca.registrar_cobranca(data_id)
    except RegraNegocio:
        return HttpResponse(status=502)  # o Mercado Pago tenta de novo depois
    return HttpResponse("ok")
