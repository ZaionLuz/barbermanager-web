"""Página inicial, cadastro de barbearia, login e saída."""
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.views import PasswordResetView
from django.db import connection
from django.http import HttpResponse
from django.urls import reverse_lazy
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from . import protecao, servicos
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
            if protecao.bloqueado("cadastro", request):
                raise RegraNegocio(protecao.MENSAGEM)
            if not p.get("aceito"):
                raise RegraNegocio("Para criar a conta, aceite os termos de uso e a política de privacidade.")
            barbearia, usuario = servicos.cadastrar_barbearia(p.get("barbearia"), p.get("nome"), p.get("email"), p.get("senha"))
            protecao.registrar("cadastro", request)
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
        if protecao.bloqueado("login", request):
            ctx["erro"] = protecao.MENSAGEM
            return render(request, "agenda/entrar.html", ctx, status=429)
        usuario = authenticate(request, username=email, password=request.POST.get("senha") or "")
        if usuario is None or not (hasattr(usuario, "perfil") or usuario.is_superuser):
            protecao.registrar("login", request)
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


class RecuperarSenha(PasswordResetView):
    """Pedido de link de senha nova, com limite de tentativas por IP."""
    template_name = "agenda/senha/pedir.html"
    email_template_name = "agenda/senha/email.txt"
    subject_template_name = "agenda/senha/assunto.txt"
    success_url = reverse_lazy("senha_enviado")

    def post(self, request, *args, **kwargs):
        if protecao.bloqueado("senha", request):
            return render(request, self.template_name, {"form": self.get_form(), "erro": protecao.MENSAGEM}, status=429)
        protecao.registrar("senha", request)
        return super().post(request, *args, **kwargs)


def saude(request):
    """Para o monitor (UptimeRobot): responde 200 se o site e o banco estão funcionando."""
    try:
        with connection.cursor() as c:
            c.execute("SELECT 1")
    except Exception:
        return HttpResponse("banco fora do ar", status=503, content_type="text/plain")
    return HttpResponse("ok", content_type="text/plain")
