"""Limite de tentativas por IP (login, cadastro, recuperar senha e agendamento online).

Usa o cache do Django. Atrás do Caddy, o IP real vem no X-Forwarded-For.
"""
from django.conf import settings
from django.core.cache import cache

LIMITES = {
    # chave: (máximo de tentativas, janela em segundos)
    "login": (10, 15 * 60),
    "cadastro": (5, 60 * 60),
    "senha": (5, 60 * 60),
    "agendar": (10, 60 * 60),
}
MENSAGEM = "Muitas tentativas seguidas. Espere alguns minutos e tente de novo."


def ip(request):
    remoto = request.META.get("REMOTE_ADDR", "")
    encaminhado = request.META.get("HTTP_X_FORWARDED_FOR", "")
    if encaminhado and remoto in ("127.0.0.1", "::1"):  # só confia no cabeçalho vindo do proxy local
        return encaminhado.split(",")[-1].strip()
    return remoto


def _chave(tipo, request):
    return f"limite:{tipo}:{ip(request)}"


def bloqueado(tipo, request):
    if not settings.LIMITE_TENTATIVAS:
        return False
    maximo, _ = LIMITES[tipo]
    return cache.get(_chave(tipo, request), 0) >= maximo


def registrar(tipo, request):
    if not settings.LIMITE_TENTATIVAS:
        return
    _, janela = LIMITES[tipo]
    chave = _chave(tipo, request)
    if cache.add(chave, 1, janela):
        return
    try:
        cache.incr(chave)
    except ValueError:
        cache.set(chave, 1, janela)
