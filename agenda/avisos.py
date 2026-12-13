"""E-mail para a barbearia quando um cliente marca pelo link."""
import logging
import threading

from django.conf import settings
from django.core.mail import send_mail
from django.db import transaction

from .templatetags.formatos import moeda, telefone

log = logging.getLogger(__name__)


def _enviar(assunto, texto, para):
    try:
        send_mail(assunto, texto, None, para)
    except Exception:  # e-mail fora do ar não pode atrapalhar o agendamento
        log.exception("Falha ao enviar aviso de agendamento")


def novo_agendamento(agendamento):
    b = agendamento.barbearia
    if not b.avisar_email:
        return
    para = [p.usuario.email for p in b.usuarios.select_related("usuario") if p.usuario.email]
    if not para:
        return
    a = agendamento
    assunto = f"Novo horário: {a.cliente.nome}, {a.inicio:%d/%m} às {a.inicio:%H:%M}"
    texto = (f"{a.cliente.nome} marcou pelo link da {b.nome}:\n\n"
             f"{a.servico.nome} com {a.barbeiro.nome}\n"
             f"{a.inicio:%d/%m/%Y} às {a.inicio:%H:%M} · {moeda(a.valor)}\n"
             f"WhatsApp do cliente: {telefone(a.cliente.telefone)}\n\n"
             "Veja a agenda no painel do BarberManager.\n"
             "Para parar de receber estes e-mails, desmarque a opção na tela Barbearia do painel.\n")
    if settings.TESTANDO:
        transaction.on_commit(lambda: _enviar(assunto, texto, para))
    else:
        transaction.on_commit(lambda: threading.Thread(target=_enviar, args=(assunto, texto, para), daemon=True).start())
