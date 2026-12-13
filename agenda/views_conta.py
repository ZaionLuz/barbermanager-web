"""Página inicial, cadastro de barbearia, login e saída."""
from django.contrib.auth import authenticate, login, logout
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from . import servicos
from .validacao import RegraNegocio


def inicio(request):
    return render(request, "agenda/inicio.html")


def cadastro(request):
    if request.user.is_authenticated:
        return redirect("painel")
    ctx = {"dados": {}}
    if request.method == "POST":
        p = request.POST
        ctx["dados"] = {k: p.get(k, "") for k in ("barbearia", "nome", "email", "aceito")}
        try:
            if not p.get("aceito"):
                raise RegraNegocio("Para criar a conta, aceite os termos de uso e a política de privacidade.")
            barbearia, usuario = servicos.cadastrar_barbearia(p.get("barbearia"), p.get("nome"), p.get("email"), p.get("senha"))
            barbearia.termos_aceitos_em = servicos.agora()
            barbearia.save(update_fields=["termos_aceitos_em"])
        except RegraNegocio as e:
            ctx["erro"] = str(e)
        else:
            login(request, usuario)
            return redirect("/painel/?bemvindo=1")
    return render(request, "agenda/cadastro.html", ctx)


def _destino(usuario):
    """O dono da plataforma (sem barbearia) vai para a gestão; os barbeiros, para o painel."""
    return "painel" if hasattr(usuario, "perfil") else "gestao"


def entrar(request):
    if request.user.is_authenticated:
        return redirect(_destino(request.user))
    proximo = request.POST.get("next") or request.GET.get("next") or ""
    ctx = {"next": proximo, "email": ""}
    if request.method == "POST":
        email = (request.POST.get("email") or "").strip().lower()
        ctx["email"] = email
        usuario = authenticate(request, username=email, password=request.POST.get("senha") or "")
        if usuario is None or not (hasattr(usuario, "perfil") or usuario.is_superuser):
            ctx["erro"] = "E-mail ou senha incorretos."
        else:
            login(request, usuario)
            if not request.POST.get("lembrar"):
                request.session.set_expiry(0)
            if proximo and url_has_allowed_host_and_scheme(proximo, {request.get_host()}, request.is_secure()):
                return redirect(proximo)
            return redirect(_destino(usuario))
    return render(request, "agenda/entrar.html", ctx)


@require_POST
def sair(request):
    logout(request)
    return redirect("inicio")
