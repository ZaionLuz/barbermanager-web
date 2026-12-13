"""Termos de uso e política de privacidade."""
from django.conf import settings
from django.shortcuts import render

ATUALIZADO = "13 de dezembro de 2026"


def _ctx():
    return {"atualizado": ATUALIZADO, "contato": settings.CONTATO_EMAIL}


def termos(request):
    return render(request, "agenda/legal/termos.html", _ctx())


def privacidade(request):
    return render(request, "agenda/legal/privacidade.html", _ctx())
