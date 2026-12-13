"""Regras de negócio. As telas só chamam estas funções.

Todas recebem a barbearia logada e só enxergam os dados dela.

Agendamento:
 - só em dia e horário de funcionamento, com o serviço inteiro cabendo no expediente;
 - nunca no passado; barbeiro e serviço precisam estar ativos;
 - o barbeiro não pode ter dois atendimentos ao mesmo tempo. A gravação trava o barbeiro no
   banco, então dois clientes marcando ao mesmo tempo não pegam o mesmo horário;
 - só AGENDADO pode ser cancelado ou concluído; não se conclui o que ainda não começou;
 - atendimento concluído não pode ser excluído, porque faz parte do faturamento.
"""
import unicodedata
import re
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta
from decimal import Decimal, ROUND_HALF_UP

from django.contrib.auth.models import User
from django.db import IntegrityError, transaction

from . import validacao as v
from .models import DIAS_TESTE, Agendamento, Barbearia, Barbeiro, Cliente, Perfil, Servico
from .validacao import RegraNegocio

PASSO_MINUTOS = 30          # intervalo entre os horários oferecidos no link público
DIAS_ONLINE = 30            # até quantos dias à frente o cliente pode marcar online
LIMITE_ONLINE_POR_TELEFONE = 3

Status = Agendamento.Status


def agora():
    """Hora atual de Brasília. Os testes substituem esta função."""
    return datetime.now().replace(second=0, microsecond=0)


# ---------------------------------------------------------------- cadastro da barbearia

def gerar_slug(nome):
    """'Barbearia do Zé' vira 'barbearia-do-ze'; se já existir, 'barbearia-do-ze-2' e assim por diante."""
    base = unicodedata.normalize("NFD", nome).encode("ascii", "ignore").decode().lower()
    base = re.sub(r"[^a-z0-9]+", "-", base).strip("-")[:50].strip("-") or "barbearia"
    from .subdominio import RESERVADOS
    slug, i = base, 2
    while slug in RESERVADOS or Barbearia.objects.filter(slug=slug).exists():
        slug, i = f"{base}-{i}", i + 1
    return slug


@transaction.atomic
def cadastrar_barbearia(nome_barbearia, seu_nome, email, senha):
    """Cria a barbearia, o usuário dono, ele como barbeiro e três serviços iniciais."""
    nome_b = v.texto(nome_barbearia, 3, 100, "O nome da barbearia")
    nome = v.texto(seu_nome, 3, 100, "Seu nome")
    mail = v.email(email, obrigatorio=True)
    if not senha or len(senha) < 8:
        raise RegraNegocio("A senha precisa ter pelo menos 8 caracteres.")
    if User.objects.filter(username__iexact=mail).exists():
        raise RegraNegocio("Já existe uma conta com esse e-mail.")
    barbearia = Barbearia.objects.create(nome=nome_b, slug=gerar_slug(nome_b),
                                         teste_ate=agora().date() + timedelta(days=DIAS_TESTE))
    usuario = User.objects.create_user(username=mail, email=mail, password=senha, first_name=nome[:150])
    Perfil.objects.create(usuario=usuario, barbearia=barbearia)
    Barbeiro.objects.create(barbearia=barbearia, nome=nome)
    for n, p, d in [("Corte", "35.00", 30), ("Barba", "25.00", 20), ("Corte + barba", "55.00", 50)]:
        Servico.objects.create(barbearia=barbearia, nome=n, preco=Decimal(p), duracao_minutos=d)
    return barbearia, usuario


def salvar_barbearia(barbearia, nome, telefone, abertura, fechamento, abre_domingo, avisar_email=None):
    if abertura is None or fechamento is None or abertura >= fechamento:
        raise RegraNegocio("O horário de abertura precisa ser antes do fechamento.")
    barbearia.nome = v.texto(nome, 3, 100, "O nome da barbearia")
    barbearia.telefone = v.telefone(telefone) if telefone and telefone.strip() else ""
    barbearia.abertura = abertura
    barbearia.fechamento = fechamento
    barbearia.abre_domingo = bool(abre_domingo)
    if avisar_email is not None:
        barbearia.avisar_email = bool(avisar_email)
    barbearia.save()


# ---------------------------------------------------------------- busca segura (só da barbearia)

def _buscar(modelo, barbearia, pk, nome):
    try:
        return modelo.objects.get(pk=int(pk), barbearia=barbearia)
    except (modelo.DoesNotExist, TypeError, ValueError):
        raise RegraNegocio(f"{nome} não encontrado.")


def cliente(barbearia, pk):
    return _buscar(Cliente, barbearia, pk, "Cliente")


def barbeiro(barbearia, pk):
    return _buscar(Barbeiro, barbearia, pk, "Barbeiro")


def servico(barbearia, pk):
    return _buscar(Servico, barbearia, pk, "Serviço")


# ---------------------------------------------------------------- clientes

def salvar_cliente(barbearia, pk, nome, telefone, email=""):
    n = v.texto(nome, 3, 100, "O nome")
    tel = v.telefone(telefone)
    mail = v.email(email)
    outro = Cliente.objects.filter(barbearia=barbearia, telefone=tel).exclude(pk=pk).first()
    if outro:
        raise RegraNegocio(f"Já existe um cliente com esse telefone: {outro.nome}.")
    c = Cliente(barbearia=barbearia) if pk is None else cliente(barbearia, pk)
    c.nome, c.telefone, c.email = n, tel, mail
    c.save()
    return c


def cliente_por_telefone(barbearia, nome, telefone):
    """Usado no agendamento online: acha o cliente pelo telefone ou cria um novo."""
    tel = v.telefone(telefone)
    n = v.texto(nome, 3, 100, "O nome")
    try:
        c, _ = Cliente.objects.get_or_create(barbearia=barbearia, telefone=tel, defaults={"nome": n})
    except IntegrityError:
        c = Cliente.objects.get(barbearia=barbearia, telefone=tel)
    return c


def excluir_cliente(barbearia, pk):
    c = cliente(barbearia, pk)
    if c.agendamentos.exists():
        raise RegraNegocio("Esse cliente tem agendamentos e não pode ser excluído.")
    c.delete()


# ---------------------------------------------------------------- barbeiros

def salvar_barbeiro(barbearia, pk, nome, especialidade=""):
    b = Barbeiro(barbearia=barbearia) if pk is None else barbeiro(barbearia, pk)
    b.nome = v.texto(nome, 3, 100, "O nome")
    b.especialidade = v.opcional(especialidade, 80, "A especialidade")
    b.save()
    return b


def alternar_barbeiro(barbearia, pk):
    b = barbeiro(barbearia, pk)
    b.ativo = not b.ativo
    b.save(update_fields=["ativo"])


def excluir_barbeiro(barbearia, pk):
    """Barbeiro com histórico é só inativado, para não perder o faturamento dele. Devolve True se excluiu."""
    b = barbeiro(barbearia, pk)
    if b.agendamentos.exists():
        b.ativo = False
        b.save(update_fields=["ativo"])
        return False
    b.delete()
    return True


# ---------------------------------------------------------------- serviços

def salvar_servico(barbearia, pk, nome, preco, duracao):
    n = v.texto(nome, 2, 80, "O nome do serviço")
    if Servico.objects.filter(barbearia=barbearia, nome__iexact=n).exclude(pk=pk).exists():
        raise RegraNegocio("Já existe um serviço com esse nome.")
    try:
        d = int(duracao)
    except (TypeError, ValueError):
        d = 0
    if not 5 <= d <= 240:
        raise RegraNegocio("A duração precisa ficar entre 5 e 240 minutos.")
    s = Servico(barbearia=barbearia) if pk is None else servico(barbearia, pk)
    s.nome, s.preco, s.duracao_minutos = n, v.preco(preco), d
    s.save()
    return s


def alternar_servico(barbearia, pk):
    s = servico(barbearia, pk)
    s.ativo = not s.ativo
    s.save(update_fields=["ativo"])


def excluir_servico(barbearia, pk):
    """Serviço já usado em agendamentos é só desativado. Devolve True se excluiu."""
    s = servico(barbearia, pk)
    if s.agendamentos.exists():
        s.ativo = False
        s.save(update_fields=["ativo"])
        return False
    s.delete()
    return True


# ---------------------------------------------------------------- agenda

def abre(barbearia, dia):
    return dia.weekday() != 6 or barbearia.abre_domingo


def _validar_horario(barbearia, inicio, fim):
    if inicio <= agora():
        raise RegraNegocio("Não dá para agendar num horário que já passou.")
    if not abre(barbearia, inicio.date()):
        raise RegraNegocio("A barbearia não abre nesse dia.")
    if inicio.time() < barbearia.abertura or fim.date() != inicio.date() or fim.time() > barbearia.fechamento:
        raise RegraNegocio(
            f"O atendimento precisa caber no horário de funcionamento "
            f"({barbearia.abertura:%H:%M} às {barbearia.fechamento:%H:%M}).")


def _conflitos(barbeiro_id, inicio, fim):
    return Agendamento.objects.filter(barbeiro_id=barbeiro_id, status=Status.AGENDADO,
                                      inicio__lt=fim, fim__gt=inicio)


@transaction.atomic
def _criar(barbearia, cli, barbeiro_id, servico_id, inicio, observacao, online):
    if not barbeiro_id:
        raise RegraNegocio("Escolha o barbeiro.")
    if not servico_id:
        raise RegraNegocio("Escolha o serviço.")
    if inicio is None:
        raise RegraNegocio("Escolha a data e o horário.")
    b = barbeiro(barbearia, barbeiro_id)
    s = servico(barbearia, servico_id)
    if not b.ativo:
        raise RegraNegocio(f"{b.nome} não está atendendo.")
    if not s.ativo:
        raise RegraNegocio("Esse serviço não está disponível.")
    a = Agendamento(barbearia=barbearia, cliente=cli, barbeiro=b, servico=s, inicio=inicio,
                    observacao=v.opcional(observacao, 255, "A observação"), online=online)
    a.preencher()
    _validar_horario(barbearia, a.inicio, a.fim)
    # Trava a linha do barbeiro até o fim da transação: quem tentar o mesmo barbeiro espera.
    Barbeiro.objects.select_for_update().get(pk=b.pk)
    if _conflitos(b.pk, a.inicio, a.fim).exists():
        raise RegraNegocio(f"{b.nome} já tem um atendimento nesse horário. Escolha outro.")
    a.save()
    return a


def agendar(barbearia, cliente_id, barbeiro_id, servico_id, inicio, observacao=""):
    """Agendamento feito pelo painel."""
    return _criar(barbearia, cliente(barbearia, cliente_id), barbeiro_id, servico_id, inicio, observacao, False)


def agendar_online(barbearia, nome, telefone, barbeiro_id, servico_id, inicio):
    """Agendamento feito pelo próprio cliente no link público."""
    if inicio and inicio > agora() + timedelta(days=DIAS_ONLINE):
        raise RegraNegocio(f"Dá para marcar online com até {DIAS_ONLINE} dias de antecedência.")
    cli = cliente_por_telefone(barbearia, nome, telefone)
    futuros = cli.agendamentos.filter(status=Status.AGENDADO, inicio__gt=agora()).count()
    if futuros >= LIMITE_ONLINE_POR_TELEFONE:
        raise RegraNegocio(f"Esse telefone já tem {futuros} horários marcados. Fale com a barbearia para marcar mais.")
    return _criar(barbearia, cli, barbeiro_id, servico_id, inicio, "", True)


def horarios_livres(barbearia, b, s, dia):
    """Horários livres para o link público: cabem no expediente, não chocam com ninguém e ainda não passaram."""
    if not b.ativo or not s.ativo or not abre(barbearia, dia):
        return []
    ocupados = list(_conflitos(b.pk, datetime.combine(dia, time.min), datetime.combine(dia + timedelta(days=1), time.min)))
    duracao = timedelta(minutes=s.duracao_minutos)
    limite = agora()
    livres = []
    ini = datetime.combine(dia, barbearia.abertura)
    while (ini + duracao).date() == dia and (ini + duracao).time() <= barbearia.fechamento:
        fim = ini + duracao
        if ini > limite and not any(o.inicio < fim and o.fim > ini for o in ocupados):
            livres.append(ini.time())
        ini += timedelta(minutes=PASSO_MINUTOS)
    return livres


def do_periodo(barbearia, de, ate):
    return (Agendamento.objects.filter(barbearia=barbearia, inicio__gte=datetime.combine(de, time.min),
                                       inicio__lt=datetime.combine(ate + timedelta(days=1), time.min))
            .select_related("cliente", "barbeiro", "servico"))


def do_dia(barbearia, dia):
    return do_periodo(barbearia, dia, dia)


def do_cliente(barbearia, cli):
    return cli.agendamentos.select_related("barbeiro", "servico").order_by("-inicio")


def _agendamento(barbearia, pk):
    return _buscar(Agendamento, barbearia, pk, "Agendamento")


def _exigir_agendado(a, acao):
    if a.status != Status.AGENDADO:
        raise RegraNegocio(f"Só dá para {acao} um agendamento que está como Agendado.")


def cancelar(barbearia, pk):
    a = _agendamento(barbearia, pk)
    _exigir_agendado(a, "cancelar")
    a.status = Status.CANCELADO
    a.save(update_fields=["status"])


def concluir(barbearia, pk):
    a = _agendamento(barbearia, pk)
    _exigir_agendado(a, "concluir")
    if a.inicio > agora():
        raise RegraNegocio("Não dá para concluir um atendimento que ainda não começou.")
    a.status = Status.CONCLUIDO
    a.save(update_fields=["status"])


def excluir(barbearia, pk):
    a = _agendamento(barbearia, pk)
    if a.status == Status.CONCLUIDO:
        raise RegraNegocio("Atendimento concluído não pode ser excluído: ele faz parte do faturamento.")
    a.delete()


# ---------------------------------------------------------------- relatório

@dataclass
class Linha:
    nome: str
    atendimentos: int = 0
    total: Decimal = Decimal("0")


@dataclass
class Relatorio:
    de: date
    ate: date
    agendados: int = 0
    concluidos: int = 0
    cancelados: int = 0
    online: int = 0
    faturamento: Decimal = Decimal("0")
    ticket_medio: Decimal = Decimal("0")
    por_barbeiro: list = field(default_factory=list)
    por_servico: list = field(default_factory=list)


def relatorio(barbearia, de, ate):
    """Faturamento do período. Só atendimentos concluídos entram no dinheiro."""
    if de is None or ate is None:
        raise RegraNegocio("Informe o período.")
    if ate < de:
        raise RegraNegocio("A data final precisa ser depois da inicial.")
    if (ate - de).days > 731:
        raise RegraNegocio("Escolha um período de até 2 anos.")
    r = Relatorio(de, ate)
    barbeiros, servicos_ = {}, {}
    for a in do_periodo(barbearia, de, ate):
        r.online += a.online
        if a.status == Status.AGENDADO:
            r.agendados += 1
        elif a.status == Status.CANCELADO:
            r.cancelados += 1
        else:
            r.concluidos += 1
            r.faturamento += a.valor
            for mapa, nome in ((barbeiros, a.barbeiro.nome), (servicos_, a.servico.nome)):
                linha = mapa.setdefault(nome, Linha(nome))
                linha.atendimentos += 1
                linha.total += a.valor
    if r.concluidos:
        r.ticket_medio = (r.faturamento / r.concluidos).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    r.por_barbeiro = sorted(barbeiros.values(), key=lambda l: l.total, reverse=True)
    r.por_servico = sorted(servicos_.values(), key=lambda l: l.total, reverse=True)
    return r
