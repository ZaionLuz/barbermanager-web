"""Validações e normalizações de texto usadas pelos serviços."""
import re
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP


class RegraNegocio(Exception):
    """Erro causado por dado ou ação inválida do usuário. A mensagem é mostrada na tela."""


EMAIL = re.compile(r"^[\w.+-]+@[\w-]+(\.[\w-]+)+$")


def texto(valor, minimo, maximo, campo):
    t = " ".join((valor or "").split())
    if len(t) < minimo:
        raise RegraNegocio(f"{campo} é obrigatório." if minimo <= 1 else f"{campo} precisa ter pelo menos {minimo} caracteres.")
    if len(t) > maximo:
        raise RegraNegocio(f"{campo} pode ter no máximo {maximo} caracteres.")
    return t


def opcional(valor, maximo, campo):
    if not valor or not valor.strip():
        return ""
    return texto(valor, 0, maximo, campo)


def telefone(valor):
    """Só dígitos, com DDD: 10 ou 11 números."""
    digitos = re.sub(r"\D", "", valor or "")
    if len(digitos) == 13 and digitos.startswith("55"):
        digitos = digitos[2:]
    if not 10 <= len(digitos) <= 11:
        raise RegraNegocio("Informe o telefone com DDD (10 ou 11 números).")
    return digitos


def email(valor, obrigatorio=False):
    if not valor or not valor.strip():
        if obrigatorio:
            raise RegraNegocio("Informe o e-mail.")
        return ""
    e = valor.strip().lower()
    if len(e) > 120 or not EMAIL.match(e):
        raise RegraNegocio("E-mail inválido.")
    return e


def preco(valor):
    """Aceita 35, 35,50, 35.50 e R$ 1.234,56."""
    if not valor or not str(valor).strip():
        raise RegraNegocio("Informe o preço.")
    t = str(valor).replace("R$", "").replace(" ", "").strip()
    if "," in t:
        t = t.replace(".", "").replace(",", ".")
    try:
        p = Decimal(t)
    except InvalidOperation:
        raise RegraNegocio("Preço inválido. Use, por exemplo, 35 ou 35,50.")
    if not p.is_finite() or p <= 0:
        raise RegraNegocio("O preço precisa ser maior que zero.")
    return p.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def formatar_telefone(d):
    if not d:
        return ""
    if len(d) == 11:
        return f"({d[:2]}) {d[2:7]}-{d[7:]}"
    if len(d) == 10:
        return f"({d[:2]}) {d[2:6]}-{d[6:]}"
    return d
