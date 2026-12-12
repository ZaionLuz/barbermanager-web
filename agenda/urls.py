from django.urls import path

from . import subdominio, views_conta, views_painel as p, views_publico, views_webhook

urlpatterns = [
    path("", views_conta.inicio, name="inicio"),
    path("cadastro/", views_conta.cadastro, name="cadastro"),
    path("entrar/", views_conta.entrar, name="entrar"),
    path("sair/", views_conta.sair, name="sair"),

    path("painel/", p.painel, name="painel"),
    path("painel/agendamentos/", p.novo_agendamento, name="novo_agendamento"),
    path("painel/agendamentos/<int:pk>/<str:acao>/", p.acao_agendamento, name="acao_agendamento"),
    path("painel/clientes/", p.clientes, name="clientes"),
    path("painel/clientes/salvar/", p.salvar_cliente, name="salvar_cliente"),
    path("painel/clientes/<int:pk>/", p.historico, name="historico"),
    path("painel/clientes/<int:pk>/excluir/", p.excluir_cliente, name="excluir_cliente"),
    path("painel/barbeiros/", p.barbeiros, name="barbeiros"),
    path("painel/barbeiros/salvar/", p.salvar_barbeiro, name="salvar_barbeiro"),
    path("painel/barbeiros/<int:pk>/alternar/", p.alternar_barbeiro, name="alternar_barbeiro"),
    path("painel/barbeiros/<int:pk>/excluir/", p.excluir_barbeiro, name="excluir_barbeiro"),
    path("painel/servicos/", p.servicos_view, name="servicos"),
    path("painel/servicos/salvar/", p.salvar_servico, name="salvar_servico"),
    path("painel/servicos/<int:pk>/alternar/", p.alternar_servico, name="alternar_servico"),
    path("painel/servicos/<int:pk>/excluir/", p.excluir_servico, name="excluir_servico"),
    path("painel/barbearia/", p.barbearia_view, name="barbearia"),
    path("painel/relatorio/", p.relatorio, name="relatorio"),
    path("painel/assinatura/", p.assinatura, name="assinatura"),
    path("painel/assinatura/assinar/", p.assinar, name="assinar"),
    path("painel/assinatura/cancelar/", p.cancelar_assinatura, name="cancelar_assinatura"),
    path("webhooks/mercadopago/", views_webhook.mercadopago, name="webhook_mp"),

    path("tls-ok/", subdominio.tls_ok, name="tls_ok"),
    path("b/<slug:slug>/", views_publico.agendar, name="publico"),
]
