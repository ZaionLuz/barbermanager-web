"""Formatação em português usada nas telas: {{ valor|moeda }}, {{ tel|telefone }} etc."""
from decimal import Decimal

from django import template

from ..validacao import formatar_telefone

register = template.Library()

DIAS = ["segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo"]


@register.filter
def moeda(valor):
    if valor is None or valor == "":
        return ""
    v = Decimal(valor).quantize(Decimal("0.01"))
    inteiro, centavos = f"{v:,.2f}".split(".")
    return f"R$ {inteiro.replace(',', '.')},{centavos}"


@register.filter
def decimal_br(valor):
    return "" if valor is None else str(valor).replace(".", ",")


@register.filter
def telefone(digitos):
    return formatar_telefone(digitos)


@register.filter
def whatsapp(digitos):
    return f"https://wa.me/55{digitos}" if digitos else ""


@register.filter
def dia_curto(d):
    """'terça, 15/12'."""
    if not d:
        return ""
    return f"{DIAS[d.weekday()]}, {d:%d/%m}"


@register.filter
def dia_semana(d):
    return DIAS[d.weekday()] if d else ""
