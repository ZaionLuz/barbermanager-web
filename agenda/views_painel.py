"""Telas do painel da barbearia (precisam de login)."""
from datetime import date, datetime, timedelta
from decimal import Decimal
from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from . import servicos
from .models import Agendamento
from .validacao import RegraNegocio

Status = Agendamento.Status


def painel_view(func=None, *, livre=False):
    """Exige login e entrega a barbearia do usuário logado como segundo argumento.

    Com o teste grátis e o período pago vencidos, manda para a tela de assinatura
    (menos nas telas marcadas com livre=True).
    """
    def decorador(f):
        @login_required
        @wraps(f)
        def interna(request, *args, **kwargs):
            if not hasattr(request.user, "perfil"):
                return redirect("gestao")
            barbearia = request.user.perfil.barbearia
            if not livre and not barbearia.ativa(servicos.agora().date()):
                return redirect("assinatura")
            return f(request, barbearia, *args, **kwargs)
        return interna
    return decorador(func) if func else decorador


def executar(request, sucesso, acao):
    """Roda a ação; mostra a mensagem de sucesso ou o erro de regra de negócio. Devolve True se deu certo."""
    try:
        resultado = acao()
    except RegraNegocio as e:
        messages.error(request, str(e))
        return False
    if callable(sucesso):
        sucesso = sucesso(resultado)
    if sucesso:
        messages.success(request, sucesso)
    return True


def _data(valor):
    try:
        return date.fromisoformat(valor) if valor else None
    except ValueError:
        return None


def _hora(valor):
    try:
        return datetime.strptime(valor, "%H:%M").time() if valor else None
    except ValueError:
        return None


def _id(valor):
    return int(valor) if valor and str(valor).isdigit() else None


# ---------------------------------------------------------------- agenda

@painel_view
def painel(request, barbearia):
    hoje = servicos.agora().date()
    dia = _data(request.GET.get("dia")) or hoje
    lista = list(servicos.do_dia(barbearia, dia))
    validos = [a for a in lista if a.status != Status.CANCELADO]
    return render(request, "agenda/painel/agenda.html", {
        "ativo": "agenda", "dia": dia, "hoje": hoje, "agora": servicos.agora(),
        "anterior": dia - timedelta(days=1), "proximo": dia + timedelta(days=1),
        "abre": servicos.abre(barbearia, dia), "agendamentos": lista,
        "quantidade": len(validos), "previsto": sum((a.valor for a in validos), Decimal("0")),
        "clientes": barbearia.clientes.all(), "barbeiros": barbearia.barbeiros.filter(ativo=True),
        "servicos": barbearia.servicos.filter(ativo=True), "bemvindo": "bemvindo" in request.GET,
    })


@painel_view
@require_POST
def novo_agendamento(request, barbearia):
    p = request.POST
    data, hora = _data(p.get("data")), _hora(p.get("hora"))

    def acao():
        cliente_id = _id(p.get("cliente"))
        if cliente_id is None:
            if not (p.get("novo_nome") or "").strip():
                raise RegraNegocio("Escolha um cliente ou cadastre um novo.")
            cliente_id = servicos.cliente_por_telefone(barbearia, p.get("novo_nome"), p.get("novo_telefone")).pk
        inicio = datetime.combine(data, hora) if data and hora else None
        servicos.agendar(barbearia, cliente_id, _id(p.get("barbeiro")), _id(p.get("servico")), inicio, p.get("observacao"))

    executar(request, "Agendamento criado.", acao)
    return redirect(f"/painel/?dia={data}" if data else "/painel/")


ACOES = {
    "concluir": (servicos.concluir, "Atendimento concluído."),
    "cancelar": (servicos.cancelar, "Agendamento cancelado."),
    "excluir": (servicos.excluir, "Agendamento excluído."),
}


@painel_view
@require_POST
def acao_agendamento(request, barbearia, pk, acao):
    funcao, texto = ACOES.get(acao, (None, None))
    if funcao is None:
        messages.error(request, "Ação desconhecida.")
    else:
        executar(request, texto, lambda: funcao(barbearia, pk))
    dia = _data(request.POST.get("dia"))
    return redirect(f"/painel/?dia={dia}" if dia else "/painel/")


# ---------------------------------------------------------------- clientes

@painel_view
def clientes(request, barbearia):
    busca = (request.GET.get("busca") or "").strip()
    lista = barbearia.clientes.all()
    if busca:
        digitos = "".join(c for c in busca if c.isdigit())
        lista = [c for c in lista if busca.lower() in c.nome.lower() or (digitos and digitos in c.telefone)]
    editar = _id(request.GET.get("editar"))
    try:
        edicao = servicos.cliente(barbearia, editar) if editar else None
    except RegraNegocio:
        edicao = None
    return render(request, "agenda/painel/clientes.html", {"ativo": "clientes", "clientes": lista, "busca": busca, "edicao": edicao})


@painel_view
@require_POST
def salvar_cliente(request, barbearia):
    p = request.POST
    pk = _id(p.get("id"))
    ok = executar(request, "Cliente atualizado." if pk else "Cliente cadastrado.",
                  lambda: servicos.salvar_cliente(barbearia, pk, p.get("nome"), p.get("telefone"), p.get("email")))
    return redirect(f"/painel/clientes/?editar={pk}" if not ok and pk else "/painel/clientes/")


@painel_view
@require_POST
def excluir_cliente(request, barbearia, pk):
    executar(request, "Cliente excluído.", lambda: servicos.excluir_cliente(barbearia, pk))
    return redirect("clientes")


@painel_view
def historico(request, barbearia, pk):
    try:
        cliente = servicos.cliente(barbearia, pk)
    except RegraNegocio as e:
        messages.error(request, str(e))
        return redirect("clientes")
    lista = list(servicos.do_cliente(barbearia, cliente))
    concluidos = [a for a in lista if a.status == Status.CONCLUIDO]
    return render(request, "agenda/painel/cliente.html", {
        "ativo": "clientes", "cliente": cliente, "agendamentos": lista, "concluidos": len(concluidos),
        "gasto": sum((a.valor for a in concluidos), Decimal("0")),
        "ultimo": concluidos[0].inicio if concluidos else None,
    })


# ---------------------------------------------------------------- barbeiros

@painel_view
def barbeiros(request, barbearia):
    editar = _id(request.GET.get("editar"))
    edicao = barbearia.barbeiros.filter(pk=editar).first() if editar else None
    return render(request, "agenda/painel/barbeiros.html", {"ativo": "barbeiros", "barbeiros": barbearia.barbeiros.all(), "edicao": edicao})


@painel_view
@require_POST
def salvar_barbeiro(request, barbearia):
    p = request.POST
    pk = _id(p.get("id"))
    executar(request, "Barbeiro atualizado." if pk else "Barbeiro cadastrado.",
             lambda: servicos.salvar_barbeiro(barbearia, pk, p.get("nome"), p.get("especialidade")))
    return redirect("barbeiros")


@painel_view
@require_POST
def alternar_barbeiro(request, barbearia, pk):
    executar(request, "Situação do barbeiro atualizada.", lambda: servicos.alternar_barbeiro(barbearia, pk))
    return redirect("barbeiros")


@painel_view
@require_POST
def excluir_barbeiro(request, barbearia, pk):
    executar(request, lambda excluiu: "Barbeiro excluído." if excluiu
             else "Esse barbeiro tem histórico, então foi inativado em vez de excluído.",
             lambda: servicos.excluir_barbeiro(barbearia, pk))
    return redirect("barbeiros")


# ---------------------------------------------------------------- serviços

@painel_view
def servicos_view(request, barbearia):
    editar = _id(request.GET.get("editar"))
    edicao = barbearia.servicos.filter(pk=editar).first() if editar else None
    return render(request, "agenda/painel/servicos.html", {"ativo": "servicos", "servicos": barbearia.servicos.all(), "edicao": edicao})


@painel_view
@require_POST
def salvar_servico(request, barbearia):
    p = request.POST
    pk = _id(p.get("id"))
    ok = executar(request, "Serviço atualizado." if pk else "Serviço cadastrado.",
                  lambda: servicos.salvar_servico(barbearia, pk, p.get("nome"), p.get("preco"), p.get("duracao")))
    return redirect(f"/painel/servicos/?editar={pk}" if not ok and pk else "/painel/servicos/")


@painel_view
@require_POST
def alternar_servico(request, barbearia, pk):
    executar(request, "Situação do serviço atualizada.", lambda: servicos.alternar_servico(barbearia, pk))
    return redirect("servicos")


@painel_view
@require_POST
def excluir_servico(request, barbearia, pk):
    executar(request, lambda excluiu: "Serviço excluído." if excluiu
             else "Esse serviço já foi usado, então foi desativado em vez de excluído.",
             lambda: servicos.excluir_servico(barbearia, pk))
    return redirect("servicos")


# ---------------------------------------------------------------- barbearia e relatório

@painel_view
def barbearia_view(request, barbearia):
    if request.method == "POST":
        p = request.POST
        executar(request, "Dados da barbearia salvos.", lambda: servicos.salvar_barbearia(
            barbearia, p.get("nome"), p.get("telefone"), _hora(p.get("abertura")), _hora(p.get("fechamento")),
            p.get("abre_domingo") == "on", p.get("avisar_email") == "on"))
        return redirect("barbearia")
    from .subdominio import link_publico
    link = link_publico(request, barbearia.slug)
    return render(request, "agenda/painel/barbearia.html", {"ativo": "barbearia", "barbearia": barbearia, "link": link})


@painel_view
def relatorio(request, barbearia):
    hoje = servicos.agora().date()
    de = _data(request.GET.get("de")) or hoje.replace(day=1)
    ate = _data(request.GET.get("ate")) or hoje
    inicio_mes = hoje.replace(day=1)
    fim_mes_passado = inicio_mes - timedelta(days=1)
    ctx = {"ativo": "relatorio", "de": de, "ate": ate,
           "atalhos": [("Este mês", inicio_mes, hoje),
                       ("Mês passado", fim_mes_passado.replace(day=1), fim_mes_passado),
                       ("Últimos 7 dias", hoje - timedelta(days=6), hoje)]}
    try:
        ctx["r"] = servicos.relatorio(barbearia, de, ate)
    except RegraNegocio as e:
        ctx["erro"] = str(e)
    return render(request, "agenda/painel/relatorio.html", ctx)


# ---------------------------------------------------------------- assinatura

@painel_view(livre=True)
def assinatura(request, barbearia):
    from . import cobranca
    if request.GET.get("preapproval_id") or (request.GET.get("retorno") and barbearia.mp_assinatura_id):
        executar(request, None, lambda: cobranca.sincronizar_assinatura(
            request.GET.get("preapproval_id") or barbearia.mp_assinatura_id))
        barbearia.refresh_from_db()
    hoje = servicos.agora().date()
    return render(request, "agenda/painel/assinatura.html", {
        "ativo": "assinatura", "barbearia": barbearia, "hoje": hoje,
        "ativa": barbearia.ativa(hoje), "em_teste": barbearia.em_teste(hoje),
        "valor": cobranca.valor_plano(), "configurado": cobranca.configurado()})


@require_POST
@painel_view(livre=True)
def assinar(request, barbearia):
    from . import cobranca
    retorno = request.build_absolute_uri("/painel/assinatura/?retorno=1")
    retorno = "https://" + retorno.split("://", 1)[1]  # o Mercado Pago só aceita https
    try:
        link = cobranca.criar_assinatura(barbearia, request.user.email, retorno)
    except RegraNegocio as e:
        messages.error(request, str(e))
        return redirect("assinatura")
    return redirect(link)


@require_POST
@painel_view(livre=True)
def cancelar_assinatura(request, barbearia):
    from . import cobranca
    executar(request, "Assinatura cancelada. Seu acesso continua até o fim do período pago.",
             lambda: cobranca.cancelar_assinatura(barbearia))
    return redirect("assinatura")
