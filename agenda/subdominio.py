"""Subdomínio por barbearia: barbearia-do-ze.SITE_DOMINIO abre a página de agendamento dela."""
from django.conf import settings
from django.http import HttpResponse, HttpResponseNotFound
from django.urls import path

from .models import Barbearia

RESERVADOS = {"www", "painel", "admin", "api", "app", "mail", "static"}


def subdominio_de(host):
    """'ze.exemplo.com' com SITE_DOMINIO 'exemplo.com' vira 'ze'; fora disso, None."""
    dominio = settings.SITE_DOMINIO
    host = host.split(":")[0].lower().rstrip(".")
    if not dominio or not host.endswith("." + dominio):
        return None
    sub = host[: -len(dominio) - 1]
    return None if "." in sub or sub in RESERVADOS else sub


def link_publico(request, slug):
    """Endereço que o barbeiro manda para os clientes."""
    if settings.SITE_DOMINIO:
        return f"{request.scheme}://{slug}.{settings.SITE_DOMINIO}/"
    return request.build_absolute_uri(f"/b/{slug}/")


def tls_ok(request):
    """O Caddy pergunta aqui antes de emitir o certificado HTTPS de um subdomínio."""
    dominio = request.GET.get("domain", "").lower()
    if dominio in (settings.SITE_DOMINIO, "www." + settings.SITE_DOMINIO):
        return HttpResponse("ok")
    sub = subdominio_de(dominio)
    if sub and Barbearia.objects.filter(slug=sub).exists():
        return HttpResponse("ok")
    return HttpResponseNotFound("não")


def _agendar(request):
    from .views_publico import agendar
    return agendar(request, request.barbearia_slug)


def _legal(nome):
    def view(request):
        from . import views_legal
        return getattr(views_legal, nome)(request)
    return view


urlpatterns_subdominio = [
    path("", _agendar, name="publico_sub"),
    path("termos/", _legal("termos")),
    path("privacidade/", _legal("privacidade")),
]


class SubdominioMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        sub = subdominio_de(request.get_host())
        if sub:
            request.barbearia_slug = sub
            request.urlconf = "agenda.subdominio"
        return self.get_response(request)


urlpatterns = urlpatterns_subdominio
