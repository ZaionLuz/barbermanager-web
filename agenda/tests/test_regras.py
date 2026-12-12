"""Testes das regras de negócio. "Agora" é sempre segunda-feira, 07/01/2030, às 10:00."""
from datetime import date, datetime, time
from decimal import Decimal
from unittest import mock

from django.test import TestCase

from agenda import servicos
from agenda.models import Agendamento
from agenda.validacao import RegraNegocio

AGORA = datetime(2030, 1, 7, 10, 0)
Status = Agendamento.Status


def terca(h, m=0):
    return datetime(2030, 1, 8, h, m)


class Base(TestCase):
    def setUp(self):
        p = mock.patch("agenda.servicos.agora", return_value=AGORA)
        p.start()
        self.addCleanup(p.stop)
        self.loja, _ = servicos.cadastrar_barbearia("Barbearia Teste", "Dono Teste", "dono@teste.com", "senha1234")
        self.joao = servicos.salvar_cliente(self.loja, None, "João Silva", "(88) 99999-1111")
        self.carlos = servicos.salvar_barbeiro(self.loja, None, "Carlos")
        self.corte = self.loja.servicos.get(nome="Corte")  # 30 min, R$ 35

    def agendar(self, inicio, barbeiro=None, servico=None):
        return servicos.agendar(self.loja, self.joao.pk, (barbeiro or self.carlos).pk, (servico or self.corte).pk, inicio)


class AgendaTest(Base):
    def test_agenda_dentro_do_horario(self):
        a = servicos.agendar(self.loja, self.joao.pk, self.carlos.pk, self.corte.pk, terca(9), "  primeira vez ")
        self.assertEqual(a.status, Status.AGENDADO)
        self.assertEqual(a.fim, terca(9, 30))
        self.assertEqual(a.observacao, "primeira vez")

    def test_recusa_passado_domingo_e_fora_do_expediente(self):
        for inicio in [datetime(2030, 1, 7, 9, 0), datetime(2030, 1, 13, 10, 0), terca(7, 30), terca(19, 45)]:
            with self.assertRaises(RegraNegocio):
                self.agendar(inicio)
        self.agendar(terca(19, 30))

    def test_abre_domingo_quando_configurado(self):
        servicos.salvar_barbearia(self.loja, "Barbearia Teste", "", time(9), time(18), True)
        self.agendar(datetime(2030, 1, 13, 10, 0))
        with self.assertRaises(RegraNegocio):
            self.agendar(terca(8, 30))

    def test_detecta_conflito_pela_duracao(self):
        self.agendar(terca(9))
        with self.assertRaises(RegraNegocio):
            self.agendar(terca(9, 15))
        self.agendar(terca(9, 30))
        andre = servicos.salvar_barbeiro(self.loja, None, "André")
        self.agendar(terca(9), barbeiro=andre)

    def test_cancelamento_libera_o_horario(self):
        a = self.agendar(terca(9))
        servicos.cancelar(self.loja, a.pk)
        self.agendar(terca(9))

    def test_barbeiro_inativo_nao_recebe_agendamento(self):
        servicos.alternar_barbeiro(self.loja, self.carlos.pk)
        with self.assertRaises(RegraNegocio):
            self.agendar(terca(9))

    def test_preco_fica_congelado(self):
        a = self.agendar(terca(9))
        servicos.salvar_servico(self.loja, self.corte.pk, "Corte", "40", 30)
        a.refresh_from_db()
        self.assertEqual(a.valor, Decimal("35.00"))

    def test_nao_conclui_futuro_e_nao_exclui_concluido(self):
        futuro = self.agendar(terca(9))
        with self.assertRaises(RegraNegocio):
            servicos.concluir(self.loja, futuro.pk)
        hoje = self.agendar(datetime(2030, 1, 7, 10, 30))
        with mock.patch("agenda.servicos.agora", return_value=datetime(2030, 1, 7, 11, 0)):
            servicos.concluir(self.loja, hoje.pk)
        with self.assertRaises(RegraNegocio):
            servicos.excluir(self.loja, hoje.pk)
        with self.assertRaises(RegraNegocio):
            servicos.cancelar(self.loja, hoje.pk)

    def test_horarios_livres_pulam_ocupados_e_passado(self):
        self.agendar(terca(9))
        livres = servicos.horarios_livres(self.loja, self.carlos, self.corte, date(2030, 1, 8))
        self.assertEqual(livres[0], time(8))
        self.assertNotIn(time(9), livres)
        self.assertIn(time(9, 30), livres)
        self.assertEqual(livres[-1], time(19, 30))
        self.assertEqual(servicos.horarios_livres(self.loja, self.carlos, self.corte, AGORA.date())[0], time(10, 30))
        self.assertEqual(servicos.horarios_livres(self.loja, self.carlos, self.corte, date(2030, 1, 13)), [])

    def test_agendamento_online_cria_cliente_e_limita_por_telefone(self):
        a = servicos.agendar_online(self.loja, "Maria Souza", "11 98888-7777", self.carlos.pk, self.corte.pk, terca(10))
        self.assertTrue(a.online)
        self.assertEqual(a.cliente.telefone, "11988887777")
        for h in (11, 12):
            servicos.agendar_online(self.loja, "Maria Souza", "11988887777", self.carlos.pk, self.corte.pk, terca(h))
        with self.assertRaises(RegraNegocio):
            servicos.agendar_online(self.loja, "Maria Souza", "11988887777", self.carlos.pk, self.corte.pk, terca(13))
        self.assertEqual(self.loja.clientes.filter(nome="Maria Souza").count(), 1)

    def test_uma_barbearia_nao_enxerga_dados_da_outra(self):
        outra, _ = servicos.cadastrar_barbearia("Outra Barbearia", "Outro Dono", "outro@teste.com", "senha1234")
        with self.assertRaises(RegraNegocio):
            servicos.cliente(outra, self.joao.pk)
        with self.assertRaises(RegraNegocio):
            servicos.agendar(outra, self.joao.pk, self.carlos.pk, self.corte.pk, terca(9))
        self.assertFalse(outra.clientes.exists())

    def test_relatorio_so_soma_concluidos(self):
        a = self.agendar(datetime(2030, 1, 7, 10, 30))
        Agendamento.objects.filter(pk=a.pk).update(status=Status.CONCLUIDO)
        self.agendar(terca(9))
        r = servicos.relatorio(self.loja, date(2030, 1, 1), date(2030, 1, 31))
        self.assertEqual(r.faturamento, Decimal("35.00"))
        self.assertEqual((r.concluidos, r.agendados), (1, 1))
        self.assertEqual(r.por_barbeiro[0].nome, "Carlos")
        with self.assertRaises(RegraNegocio):
            servicos.relatorio(self.loja, date(2030, 2, 1), date(2030, 1, 1))


class CadastrosTest(Base):
    def test_valida_cadastros(self):
        for args in [("Outro", "88999991111"), ("Ze", "88999992222"), ("Fulano", "123")]:
            with self.assertRaises(RegraNegocio):
                servicos.salvar_cliente(self.loja, None, *args)
        with self.assertRaises(RegraNegocio):
            servicos.salvar_servico(self.loja, None, "corte", "30", 30)
        with self.assertRaises(RegraNegocio):
            servicos.salvar_servico(self.loja, None, "Luxo", "0", 30)
        self.assertEqual(servicos.salvar_servico(self.loja, None, "Luxo", "R$ 1.234,56", 60).preco, Decimal("1234.56"))

    def test_barbeiro_e_servico_com_historico_sao_inativados(self):
        self.agendar(terca(9))
        self.assertFalse(servicos.excluir_barbeiro(self.loja, self.carlos.pk))
        self.assertFalse(servicos.excluir_servico(self.loja, self.corte.pk))
        self.carlos.refresh_from_db()
        self.assertFalse(self.carlos.ativo)

    def test_link_sem_acento_e_unico(self):
        a, _ = servicos.cadastrar_barbearia("Barbearia do Zé", "Zé Silva", "ze1@teste.com", "senha1234")
        b, _ = servicos.cadastrar_barbearia("Barbearia do Zé!", "Zé Souza", "ze2@teste.com", "senha1234")
        self.assertEqual((a.slug, b.slug), ("barbearia-do-ze", "barbearia-do-ze-2"))

    def test_recusa_email_repetido_e_senha_curta(self):
        with self.assertRaises(RegraNegocio):
            servicos.cadastrar_barbearia("Barbearia Dois", "Ciclano", "DONO@teste.com", "senha1234")
        with self.assertRaises(RegraNegocio):
            servicos.cadastrar_barbearia("Barbearia Três", "Beltrano", "b@teste.com", "123")
