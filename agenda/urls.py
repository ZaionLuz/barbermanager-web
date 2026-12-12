from django.urls import path

from . import views_conta

urlpatterns = [
    path("", views_conta.inicio, name="inicio"),
    path("cadastro/", views_conta.cadastro, name="cadastro"),
    path("entrar/", views_conta.entrar, name="entrar"),
    path("sair/", views_conta.sair, name="sair"),
]
