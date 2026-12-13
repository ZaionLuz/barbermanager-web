from datetime import date, datetime, time, timedelta

from django.conf import settings
from django.db import models


DIAS_TESTE = 14


def fim_do_teste():
    return date.today() + timedelta(days=DIAS_TESTE)


class Barbearia(models.Model):
    """Cada barbearia é um cliente do SaaS. Todos os outros dados pertencem a uma barbearia."""

    nome = models.CharField(max_length=100)
    slug = models.SlugField(max_length=60, unique=True, help_text="Parte do link público: /b/<slug>")
    telefone = models.CharField(max_length=11, blank=True)
    abertura = models.TimeField(default=time(8, 0))
    fechamento = models.TimeField(default=time(20, 0))
    abre_domingo = models.BooleanField(default=False)
    avisar_email = models.BooleanField(default=True, help_text="Mandar e-mail a cada agendamento feito pelo link")

    # Assinatura (Mercado Pago)
    teste_ate = models.DateField(default=fim_do_teste, help_text="Último dia do teste grátis")
    pago_ate = models.DateField(null=True, blank=True, help_text="Último dia coberto por pagamento")
    mp_assinatura_id = models.CharField(max_length=64, blank=True)
    termos_aceitos_em = models.DateTimeField(null=True, blank=True)
    criada_em = models.DateTimeField(default=datetime.now)
    mp_status = models.CharField(max_length=20, blank=True, help_text="pending, authorized, paused ou cancelled")

    def __str__(self):
        return self.nome

    def acesso_ate(self):
        return max(self.teste_ate, self.pago_ate or self.teste_ate)

    def ativa(self, hoje=None):
        return (hoje or date.today()) <= self.acesso_ate()

    def situacao(self, hoje=None):
        """Para o painel de gestão: teste, pagante, cancelada, liberada ou vencida."""
        hoje = hoje or date.today()
        if not self.ativa(hoje):
            return "vencida"
        if self.mp_status == "authorized":
            return "pagante"
        if self.mp_status == "cancelled":
            return "cancelada"
        return "teste" if self.em_teste(hoje) else "liberada"

    def em_teste(self, hoje=None):
        return (hoje or date.today()) <= self.teste_ate and not self.pago_ate and self.mp_status != "authorized"


class Perfil(models.Model):
    """Liga o usuário que faz login à barbearia dele."""

    usuario = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="perfil")
    barbearia = models.ForeignKey(Barbearia, on_delete=models.CASCADE, related_name="usuarios")


class Cliente(models.Model):
    barbearia = models.ForeignKey(Barbearia, on_delete=models.CASCADE, related_name="clientes")
    nome = models.CharField(max_length=100)
    telefone = models.CharField(max_length=11)
    email = models.EmailField(max_length=120, blank=True)

    class Meta:
        ordering = ["nome"]
        constraints = [models.UniqueConstraint(fields=["barbearia", "telefone"], name="uk_cliente_telefone")]

    def __str__(self):
        return self.nome


class Barbeiro(models.Model):
    barbearia = models.ForeignKey(Barbearia, on_delete=models.CASCADE, related_name="barbeiros")
    nome = models.CharField(max_length=100)
    especialidade = models.CharField(max_length=80, blank=True)
    ativo = models.BooleanField(default=True)

    class Meta:
        ordering = ["nome"]

    def __str__(self):
        return self.nome


class Servico(models.Model):
    barbearia = models.ForeignKey(Barbearia, on_delete=models.CASCADE, related_name="servicos")
    nome = models.CharField(max_length=80)
    preco = models.DecimalField(max_digits=10, decimal_places=2)
    duracao_minutos = models.PositiveIntegerField()
    # Serviço desativado some do agendamento online, mas continua nos relatórios.
    ativo = models.BooleanField(default=True)

    class Meta:
        ordering = ["nome"]
        constraints = [models.UniqueConstraint(fields=["barbearia", "nome"], name="uk_servico_nome")]

    def __str__(self):
        return self.nome


class Agendamento(models.Model):
    class Status(models.TextChoices):
        AGENDADO = "AGENDADO", "Agendado"
        CONCLUIDO = "CONCLUIDO", "Concluído"
        CANCELADO = "CANCELADO", "Cancelado"

    barbearia = models.ForeignKey(Barbearia, on_delete=models.CASCADE, related_name="agendamentos")
    cliente = models.ForeignKey(Cliente, on_delete=models.PROTECT, related_name="agendamentos")
    barbeiro = models.ForeignKey(Barbeiro, on_delete=models.PROTECT, related_name="agendamentos")
    servico = models.ForeignKey(Servico, on_delete=models.PROTECT, related_name="agendamentos")
    inicio = models.DateTimeField()
    # Guardado para a checagem de conflito não depender da duração atual do serviço.
    fim = models.DateTimeField()
    # Preço cobrado, congelado no momento do agendamento.
    valor = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.AGENDADO)
    observacao = models.CharField(max_length=255, blank=True)
    # True quando o próprio cliente marcou pelo link público.
    online = models.BooleanField(default=False)

    class Meta:
        ordering = ["inicio"]
        indexes = [models.Index(fields=["barbeiro", "inicio"], name="idx_agendamento_barbeiro")]

    def preencher(self):
        """Calcula o fim e congela o preço a partir do serviço escolhido."""
        self.fim = self.inicio + timedelta(minutes=self.servico.duracao_minutos)
        self.valor = self.servico.preco

    def __str__(self):
        return f"{self.inicio:%d/%m/%Y %H:%M} - {self.cliente} com {self.barbeiro}"
