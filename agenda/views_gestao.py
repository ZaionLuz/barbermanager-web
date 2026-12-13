"""Painel de gestão do dono da plataforma: todas as barbearias, quem paga e quem está em teste.

Só abre para superusuário (crie com: python manage.py criar_admin).
"""
from datetime import timedelta
from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Max, Q
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from . import cobranca, servicos
from .models import Barbearia

FILTROS = [("todas", "Todas"), ("teste", "Em teste"), ("pagante", "Pagantes"),
           ("cancelada", "Canceladas"), ("liberada", "Liberadas"), ("vencida", "Vencidas")]


def so_admin(func):
    @login_required
    @wraps(func)
    def interna(request, *args, **kwargs):
        if not request.user.is_superuser:
            raise Http404
        return func(request, *args, **kwargs)
    return interna


@so_admin
def inicio(request):
    hoje = servicos.agora().date()
    desde = servicos.agora() - timedelta(days=30)
    qs = Barbearia.objects.annotate(
        n_barbeiros=Count("barbeiros", filter=Q(barbeiros__ativo=True), distinct=True),
        n_30dias=Count("agendamentos", filter=Q(agendamentos__inicio__gte=desde), distinct=True),
        ultimo=Max("agendamentos__inicio"),
    ).prefetch_related("usuarios__usuario").order_by("-criada_em")

    busca = (request.GET.get("busca") or "").strip()
    if busca:
        qs = qs.filter(Q(nome__icontains=busca) | Q(slug__icontains=busca) |
                       Q(usuarios__usuario__email__icontains=busca)).distinct()

    linhas = []
    for b in qs:
        b.sit = b.situacao(hoje)
        b.dono = next(iter(b.usuarios.all()), None)
        linhas.append(b)
    contagem = {k: sum(1 for b in linhas if b.sit == k) for k, _ in FILTROS[1:]}
    filtro = request.GET.get("filtro", "todas")
    if filtro != "todas":
        linhas = [b for b in linhas if b.sit == filtro]

    return render(request, "agenda/gestao.html", {
        "linhas": linhas, "filtros": FILTROS, "filtro": filtro, "busca": busca, "contagem": contagem,
        "total": sum(contagem.values()), "receita": contagem["pagante"] * cobranca.valor_plano(),
        "novas_30": Barbearia.objects.filter(criada_em__gte=desde).count(), "hoje": hoje,
    })


@require_POST
@so_admin
def estender(request, pk):
    """Libera mais dias de acesso sem cobrança (cortesia, parceria ou pagamento por fora)."""
    b = get_object_or_404(Barbearia, pk=pk)
    dias = int(request.POST.get("dias") or 30)
    hoje = servicos.agora().date()
    b.pago_ate = max(b.acesso_ate(), hoje) + timedelta(days=dias)
    b.save(update_fields=["pago_ate"])
    messages.success(request, f"{b.nome}: acesso liberado até {b.pago_ate:%d/%m/%Y}.")
    return redirect(request.POST.get("voltar") or "gestao")
