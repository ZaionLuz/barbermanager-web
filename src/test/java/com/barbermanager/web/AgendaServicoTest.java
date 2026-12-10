package com.barbermanager.web;

import com.barbermanager.web.modelo.Agendamento;
import com.barbermanager.web.modelo.Barbearia;
import com.barbermanager.web.modelo.Barbeiro;
import com.barbermanager.web.modelo.Cliente;
import com.barbermanager.web.modelo.Servico;
import com.barbermanager.web.modelo.StatusAgendamento;
import com.barbermanager.web.servico.AgendaServico;
import com.barbermanager.web.servico.CadastroServico;
import com.barbermanager.web.servico.CatalogoServico;
import com.barbermanager.web.servico.RegraNegocioException;
import com.barbermanager.web.servico.RelatorioServico;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.context.annotation.Import;
import org.springframework.transaction.annotation.Transactional;

import java.math.BigDecimal;
import java.time.LocalDate;
import java.time.LocalDateTime;
import java.time.LocalTime;
import java.util.List;
import java.util.UUID;

import static org.junit.jupiter.api.Assertions.*;

@SpringBootTest
@Import(RelogioFixo.class)
@Transactional
class AgendaServicoTest {

    @Autowired CadastroServico cadastro;
    @Autowired CatalogoServico catalogo;
    @Autowired AgendaServico agenda;
    @Autowired RelatorioServico relatorio;

    Long loja;
    Cliente joao;
    Barbeiro carlos;
    Servico corte; // 30 min, R$ 35

    /** Terça-feira, 08/01/2030. */
    static LocalDateTime terca(int hora, int minuto) {
        return LocalDateTime.of(2030, 1, 8, hora, minuto);
    }

    @BeforeEach
    void preparar() {
        Barbearia b = cadastro.cadastrar("Barbearia Teste", "Dono Teste", UUID.randomUUID() + "@teste.com", "senha1234");
        loja = b.getId();
        joao = catalogo.salvarCliente(loja, null, "João Silva", "(88) 99999-1111", null);
        carlos = catalogo.salvarBarbeiro(loja, null, "Carlos", null);
        corte = catalogo.servicos(loja).stream().filter(s -> s.getNome().equals("Corte")).findFirst().orElseThrow();
    }

    @Test
    void agendaDentroDoHorario() {
        Agendamento a = agenda.agendar(loja, joao.getId(), carlos.getId(), corte.getId(), terca(9, 0), " primeira vez ");
        assertEquals(StatusAgendamento.AGENDADO, a.getStatus());
        assertEquals(terca(9, 30), a.getFim());
        assertEquals("primeira vez", a.getObservacao());
    }

    @Test
    void recusaPassadoDomingoEForaDoExpediente() {
        assertThrows(RegraNegocioException.class, () -> agenda.agendar(loja, joao.getId(), carlos.getId(), corte.getId(), RelogioFixo.AGORA.minusHours(1), null));
        assertThrows(RegraNegocioException.class, () -> agenda.agendar(loja, joao.getId(), carlos.getId(), corte.getId(), LocalDateTime.of(2030, 1, 13, 10, 0), null));
        assertThrows(RegraNegocioException.class, () -> agenda.agendar(loja, joao.getId(), carlos.getId(), corte.getId(), terca(7, 30), null));
        assertThrows(RegraNegocioException.class, () -> agenda.agendar(loja, joao.getId(), carlos.getId(), corte.getId(), terca(19, 45), null));
        assertDoesNotThrow(() -> agenda.agendar(loja, joao.getId(), carlos.getId(), corte.getId(), terca(19, 30), null));
    }

    @Test
    void abreDomingoQuandoConfigurado() {
        catalogo.salvarBarbearia(loja, "Barbearia Teste", null, LocalTime.of(9, 0), LocalTime.of(18, 0), true);
        assertDoesNotThrow(() -> agenda.agendar(loja, joao.getId(), carlos.getId(), corte.getId(), LocalDateTime.of(2030, 1, 13, 10, 0), null));
        assertThrows(RegraNegocioException.class, () -> agenda.agendar(loja, joao.getId(), carlos.getId(), corte.getId(), terca(8, 30), null));
    }

    @Test
    void detectaConflitoPelaDuracao() {
        agenda.agendar(loja, joao.getId(), carlos.getId(), corte.getId(), terca(9, 0), null);
        assertThrows(RegraNegocioException.class, () -> agenda.agendar(loja, joao.getId(), carlos.getId(), corte.getId(), terca(9, 15), null));
        assertDoesNotThrow(() -> agenda.agendar(loja, joao.getId(), carlos.getId(), corte.getId(), terca(9, 30), null));
        Barbeiro andre = catalogo.salvarBarbeiro(loja, null, "André", null);
        assertDoesNotThrow(() -> agenda.agendar(loja, joao.getId(), andre.getId(), corte.getId(), terca(9, 0), null));
    }

    @Test
    void cancelamentoLiberaOHorario() {
        Agendamento a = agenda.agendar(loja, joao.getId(), carlos.getId(), corte.getId(), terca(9, 0), null);
        agenda.cancelar(loja, a.getId());
        assertDoesNotThrow(() -> agenda.agendar(loja, joao.getId(), carlos.getId(), corte.getId(), terca(9, 0), null));
    }

    @Test
    void barbeiroInativoNaoRecebeAgendamento() {
        catalogo.alternarBarbeiro(loja, carlos.getId());
        assertThrows(RegraNegocioException.class, () -> agenda.agendar(loja, joao.getId(), carlos.getId(), corte.getId(), terca(9, 0), null));
    }

    @Test
    void precoFicaCongelado() {
        Agendamento a = agenda.agendar(loja, joao.getId(), carlos.getId(), corte.getId(), terca(9, 0), null);
        catalogo.salvarServico(loja, corte.getId(), "Corte", "40", 30);
        assertEquals(new BigDecimal("35.00"), a.getValor());
    }

    @Test
    void naoConcluiFuturoENaoExcluiConcluido() {
        Agendamento futuro = agenda.agendar(loja, joao.getId(), carlos.getId(), corte.getId(), terca(9, 0), null);
        assertThrows(RegraNegocioException.class, () -> agenda.concluir(loja, futuro.getId()));

        Agendamento hojeCedo = agenda.agendar(loja, joao.getId(), carlos.getId(), corte.getId(), RelogioFixo.AGORA.plusMinutes(30), null);
        hojeCedo.setStatus(StatusAgendamento.CONCLUIDO);
        assertThrows(RegraNegocioException.class, () -> agenda.excluir(loja, hojeCedo.getId()));
        assertThrows(RegraNegocioException.class, () -> agenda.cancelar(loja, hojeCedo.getId()));
    }

    @Test
    void horariosLivresPulamOsOcupadosEOPassado() {
        agenda.agendar(loja, joao.getId(), carlos.getId(), corte.getId(), terca(9, 0), null);
        List<LocalTime> livres = agenda.horariosLivres(loja, carlos.getId(), corte.getId(), LocalDate.of(2030, 1, 8));
        assertEquals(LocalTime.of(8, 0), livres.get(0));
        assertFalse(livres.contains(LocalTime.of(9, 0)));
        assertTrue(livres.contains(LocalTime.of(9, 30)));
        assertEquals(LocalTime.of(19, 30), livres.get(livres.size() - 1));

        List<LocalTime> hoje = agenda.horariosLivres(loja, carlos.getId(), corte.getId(), RelogioFixo.AGORA.toLocalDate());
        assertEquals(LocalTime.of(10, 30), hoje.get(0));
        assertTrue(agenda.horariosLivres(loja, carlos.getId(), corte.getId(), LocalDate.of(2030, 1, 13)).isEmpty());
    }

    @Test
    void agendamentoOnlineCriaClienteELimitaPorTelefone() {
        Agendamento a = agenda.agendarOnline(loja, "Maria Souza", "11 98888-7777", carlos.getId(), corte.getId(), terca(10, 0));
        assertTrue(a.isOnline());
        assertEquals("11988887777", a.getCliente().getTelefone());
        agenda.agendarOnline(loja, "Maria Souza", "11988887777", carlos.getId(), corte.getId(), terca(11, 0));
        agenda.agendarOnline(loja, "Maria Souza", "11988887777", carlos.getId(), corte.getId(), terca(12, 0));
        assertThrows(RegraNegocioException.class,
                () -> agenda.agendarOnline(loja, "Maria Souza", "11988887777", carlos.getId(), corte.getId(), terca(13, 0)));
        assertEquals(1, catalogo.clientes(loja).stream().filter(c -> c.getNome().equals("Maria Souza")).count());
    }

    @Test
    void umaBarbeariaNaoEnxergaDadosDaOutra() {
        Long outra = cadastro.cadastrar("Outra Barbearia", "Outro Dono", UUID.randomUUID() + "@teste.com", "senha1234").getId();
        assertThrows(RegraNegocioException.class, () -> catalogo.cliente(outra, joao.getId()));
        assertThrows(RegraNegocioException.class, () -> agenda.agendar(outra, joao.getId(), carlos.getId(), corte.getId(), terca(9, 0), null));
        assertTrue(catalogo.clientes(outra).isEmpty());
    }

    @Test
    void relatorioSoSomaConcluidos() {
        Agendamento a = agenda.agendar(loja, joao.getId(), carlos.getId(), corte.getId(), RelogioFixo.AGORA.plusMinutes(30), null);
        a.setStatus(StatusAgendamento.CONCLUIDO);
        agenda.agendar(loja, joao.getId(), carlos.getId(), corte.getId(), terca(9, 0), null);
        RelatorioServico.Relatorio r = relatorio.gerar(loja, LocalDate.of(2030, 1, 1), LocalDate.of(2030, 1, 31));
        assertEquals(new BigDecimal("35.00"), r.faturamento());
        assertEquals(1, r.concluidos());
        assertEquals(1, r.agendados());
        assertEquals("Carlos", r.porBarbeiro().get(0).nome());
    }

    @Test
    void validaCadastros() {
        assertThrows(RegraNegocioException.class, () -> catalogo.salvarCliente(loja, null, "Outro", "88999991111", null));
        assertThrows(RegraNegocioException.class, () -> catalogo.salvarCliente(loja, null, "Ze", "88999992222", null));
        assertThrows(RegraNegocioException.class, () -> catalogo.salvarCliente(loja, null, "Fulano", "123", null));
        assertThrows(RegraNegocioException.class, () -> catalogo.salvarServico(loja, null, "corte", "30", 30));
        assertThrows(RegraNegocioException.class, () -> catalogo.salvarServico(loja, null, "Luxo", "0", 30));
        assertEquals(new BigDecimal("1234.56"), catalogo.salvarServico(loja, null, "Luxo", "R$ 1.234,56", 60).getPreco());
    }
}
