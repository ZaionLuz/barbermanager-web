"""Página pública da barbearia (/b/<slug>/): o cliente marca sozinho pelo celular, sem conta."""
from datetime import datetime, timedelta

from django.shortcuts import get_object_or_404, render

from . import avisos, protecao, servicos
from .models import Barbearia
from .validacao import RegraNegocio
from .views_painel import _data, _hora, _id


def agendar(request, slug):
    barbearia = get_object_or_404(Barbearia, slug=slug)
    dados = request.POST if request.method == "POST" else request.GET
    ctx = {"barbearia": barbearia}

    if request.method == "POST":
        dia, hora = _data(dados.get("dia")), _hora(dados.get("hora"))
        try:
            if protecao.bloqueado("agendar", request):
                raise RegraNegocio(protecao.MENSAGEM)
            protecao.registrar("agendar", request)
            a = servicos.agendar_online(barbearia, dados.get("nome"), dados.get("telefone"),
                                        _id(dados.get("barbeiro")), _id(dados.get("servico")),
                                        datetime.combine(dia, hora) if dia and hora else None)
        except RegraNegocio as e:
            ctx.update(erro=str(e), nome=dados.get("nome", ""), telefone=dados.get("telefone", ""))
        else:
            avisos.novo_agendamento(a)
            return render(request, "agenda/publico/confirmado.html", {"barbearia": barbearia, "a": a})

    servicos_ativos = list(barbearia.servicos.filter(ativo=True))
    barbeiros_ativos = list(barbearia.barbeiros.filter(ativo=True))
    servico = next((s for s in servicos_ativos if s.pk == _id(dados.get("servico"))), None)
    barbeiro = next((b for b in barbeiros_ativos if b.pk == _id(dados.get("barbeiro"))), None)
    ctx.update(servicos=servicos_ativos, barbeiros=barbeiros_ativos, servico=servico, barbeiro=barbeiro)

    if servico and barbeiro:
        hoje = servicos.agora().date()
        dias = [hoje + timedelta(days=i) for i in range(14) if servicos.abre(barbearia, hoje + timedelta(days=i))]
        dia = _data(dados.get("dia"))
        if not dia or dia < hoje or dia > hoje + timedelta(days=servicos.DIAS_ONLINE):
            dia = dias[0] if dias else hoje
        livres = servicos.horarios_livres(barbearia, barbeiro, servico, dia)
        hora = _hora(dados.get("hora"))
        ctx.update(dias=dias, dia=dia, horarios=livres, hora=hora if hora in livres else None)
    return render(request, "agenda/publico/agendar.html", ctx)
