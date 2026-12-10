package com.barbermanager.web.servico;

import com.barbermanager.web.modelo.Agendamento;
import com.barbermanager.web.modelo.Barbearia;
import com.barbermanager.web.modelo.Barbeiro;
import com.barbermanager.web.modelo.Cliente;
import com.barbermanager.web.modelo.Servico;
import com.barbermanager.web.modelo.StatusAgendamento;
import com.barbermanager.web.repositorio.AgendamentoRepositorio;
import com.barbermanager.web.repositorio.BarbeiroRepositorio;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.Clock;
import java.time.DayOfWeek;
import java.time.LocalDate;
import java.time.LocalDateTime;
import java.time.LocalTime;
import java.util.ArrayList;
import java.util.List;

/**
 * Regras de agendamento:
 *  - só em dia e horário de funcionamento da barbearia, com o serviço inteiro cabendo no expediente;
 *  - nunca no passado;
 *  - barbeiro e serviço precisam estar ativos;
 *  - o barbeiro não pode ter dois atendimentos ao mesmo tempo (a checagem trava o barbeiro,
 *    então dois clientes marcando ao mesmo tempo não pegam o mesmo horário);
 *  - só AGENDADO pode ser cancelado ou concluído; não se conclui o que ainda não começou;
 *  - atendimento concluído não pode ser excluído, porque faz parte do faturamento.
 */
@Service
@Transactional
public class AgendaServico {

    /** Intervalo entre os horários oferecidos no agendamento online. */
    public static final int PASSO_MINUTOS = 30;
    /** Até quantos dias à frente o cliente pode marcar online. */
    public static final int DIAS_ONLINE = 30;
    /** Agendamentos futuros que um mesmo telefone pode ter ao mesmo tempo pelo link público. */
    public static final int LIMITE_ONLINE_POR_TELEFONE = 3;

    private final AgendamentoRepositorio agendamentos;
    private final BarbeiroRepositorio barbeiros;
    private final CatalogoServico catalogo;
    private final Clock relogio;

    public AgendaServico(AgendamentoRepositorio agendamentos, BarbeiroRepositorio barbeiros,
                         CatalogoServico catalogo, Clock relogio) {
        this.agendamentos = agendamentos;
        this.barbeiros = barbeiros;
        this.catalogo = catalogo;
        this.relogio = relogio;
    }

    public LocalDateTime agora() {
        return LocalDateTime.now(relogio);
    }

    /** Agendamento feito pelo painel. */
    public Agendamento agendar(Long barbeariaId, Long clienteId, Long barbeiroId, Long servicoId,
                               LocalDateTime inicio, String observacao) {
        Cliente cliente = catalogo.cliente(barbeariaId, clienteId);
        return criar(barbeariaId, cliente, barbeiroId, servicoId, inicio, observacao, false);
    }

    /** Agendamento feito pelo próprio cliente no link público. */
    public Agendamento agendarOnline(Long barbeariaId, String nome, String telefone, Long barbeiroId,
                                     Long servicoId, LocalDateTime inicio) {
        if (inicio != null && inicio.isAfter(agora().plusDays(DIAS_ONLINE))) {
            throw new RegraNegocioException("Dá para marcar online com até " + DIAS_ONLINE + " dias de antecedência.");
        }
        Cliente cliente = catalogo.clientePorTelefone(barbeariaId, nome, telefone);
        long futuros = agendamentos.findByBarbeariaIdAndClienteIdOrderByInicioDesc(barbeariaId, cliente.getId()).stream()
                .filter(a -> a.getStatus() == StatusAgendamento.AGENDADO && a.getInicio().isAfter(agora()))
                .count();
        if (futuros >= LIMITE_ONLINE_POR_TELEFONE) {
            throw new RegraNegocioException("Esse telefone já tem " + futuros
                    + " horários marcados. Fale com a barbearia para marcar mais.");
        }
        return criar(barbeariaId, cliente, barbeiroId, servicoId, inicio, null, true);
    }

    private Agendamento criar(Long barbeariaId, Cliente cliente, Long barbeiroId, Long servicoId,
                              LocalDateTime inicio, String observacao, boolean online) {
        if (barbeiroId == null) throw new RegraNegocioException("Escolha o barbeiro.");
        if (servicoId == null) throw new RegraNegocioException("Escolha o serviço.");
        if (inicio == null) throw new RegraNegocioException("Escolha a data e o horário.");
        Barbearia barbearia = catalogo.barbearia(barbeariaId);
        Barbeiro barbeiro = catalogo.barbeiro(barbeariaId, barbeiroId);
        Servico servico = catalogo.servico(barbeariaId, servicoId);
        if (!barbeiro.isAtivo()) throw new RegraNegocioException(barbeiro.getNome() + " não está atendendo.");
        if (!servico.isAtivo()) throw new RegraNegocioException("Esse serviço não está disponível.");

        Agendamento a = new Agendamento(barbearia, cliente, barbeiro, servico, inicio, online);
        a.setObservacao(Validacao.opcional(observacao, 255, "A observação"));
        validarHorario(barbearia, a.getInicio(), a.getFim());

        barbeiros.travar(barbeiro.getId());
        if (!agendamentos.conflitos(barbeiro.getId(), a.getInicio(), a.getFim(), null).isEmpty()) {
            throw new RegraNegocioException(barbeiro.getNome() + " já tem um atendimento nesse horário. Escolha outro.");
        }
        return agendamentos.save(a);
    }

    void validarHorario(Barbearia barbearia, LocalDateTime inicio, LocalDateTime fim) {
        if (!inicio.isAfter(agora())) {
            throw new RegraNegocioException("Não dá para agendar num horário que já passou.");
        }
        if (!abre(barbearia, inicio.toLocalDate())) {
            throw new RegraNegocioException("A barbearia não abre nesse dia.");
        }
        if (inicio.toLocalTime().isBefore(barbearia.getAbertura())
                || !fim.toLocalDate().equals(inicio.toLocalDate())
                || fim.toLocalTime().isAfter(barbearia.getFechamento())) {
            throw new RegraNegocioException("O atendimento precisa caber no horário de funcionamento ("
                    + barbearia.getAbertura() + " às " + barbearia.getFechamento() + ").");
        }
    }

    public boolean abre(Barbearia barbearia, LocalDate dia) {
        return dia.getDayOfWeek() != DayOfWeek.SUNDAY || barbearia.isAbreDomingo();
    }

    /** Horários livres para o link público: cabem no expediente, não chocam com ninguém e ainda não passaram. */
    @Transactional(readOnly = true)
    public List<LocalTime> horariosLivres(Long barbeariaId, Long barbeiroId, Long servicoId, LocalDate dia) {
        Barbearia barbearia = catalogo.barbearia(barbeariaId);
        Barbeiro barbeiro = catalogo.barbeiro(barbeariaId, barbeiroId);
        Servico servico = catalogo.servico(barbeariaId, servicoId);
        List<LocalTime> livres = new ArrayList<>();
        if (!barbeiro.isAtivo() || !servico.isAtivo() || !abre(barbearia, dia)) return livres;

        List<Agendamento> ocupados = agendamentos.ocupadosDoBarbeiro(barbeiro.getId(),
                dia.atStartOfDay(), dia.plusDays(1).atStartOfDay());
        LocalDateTime limite = agora();
        for (LocalDateTime ini = dia.atTime(barbearia.getAbertura());
             !ini.plusMinutes(servico.getDuracaoMinutos()).toLocalTime().isAfter(barbearia.getFechamento())
                     && ini.toLocalDate().equals(dia);
             ini = ini.plusMinutes(PASSO_MINUTOS)) {
            LocalDateTime inicio = ini;
            LocalDateTime fim = ini.plusMinutes(servico.getDuracaoMinutos());
            if (!fim.toLocalDate().equals(dia)) break;
            boolean choca = ocupados.stream().anyMatch(o -> o.getInicio().isBefore(fim) && o.getFim().isAfter(inicio));
            if (inicio.isAfter(limite) && !choca) livres.add(inicio.toLocalTime());
        }
        return livres;
    }

    @Transactional(readOnly = true)
    public List<Agendamento> doDia(Long barbeariaId, LocalDate dia) {
        return agendamentos.findByBarbeariaIdAndInicioGreaterThanEqualAndInicioLessThanOrderByInicio(
                barbeariaId, dia.atStartOfDay(), dia.plusDays(1).atStartOfDay());
    }

    @Transactional(readOnly = true)
    public List<Agendamento> doPeriodo(Long barbeariaId, LocalDate de, LocalDate ate) {
        return agendamentos.findByBarbeariaIdAndInicioGreaterThanEqualAndInicioLessThanOrderByInicio(
                barbeariaId, de.atStartOfDay(), ate.plusDays(1).atStartOfDay());
    }

    @Transactional(readOnly = true)
    public List<Agendamento> doCliente(Long barbeariaId, Long clienteId) {
        return agendamentos.findByBarbeariaIdAndClienteIdOrderByInicioDesc(barbeariaId, clienteId);
    }

    public void cancelar(Long barbeariaId, Long id) {
        Agendamento a = buscar(barbeariaId, id);
        exigirAgendado(a, "cancelar");
        a.setStatus(StatusAgendamento.CANCELADO);
    }

    public void concluir(Long barbeariaId, Long id) {
        Agendamento a = buscar(barbeariaId, id);
        exigirAgendado(a, "concluir");
        if (a.getInicio().isAfter(agora())) {
            throw new RegraNegocioException("Não dá para concluir um atendimento que ainda não começou.");
        }
        a.setStatus(StatusAgendamento.CONCLUIDO);
    }

    public void excluir(Long barbeariaId, Long id) {
        Agendamento a = buscar(barbeariaId, id);
        if (a.getStatus() == StatusAgendamento.CONCLUIDO) {
            throw new RegraNegocioException("Atendimento concluído não pode ser excluído: ele faz parte do faturamento.");
        }
        agendamentos.delete(a);
    }

    private Agendamento buscar(Long barbeariaId, Long id) {
        return agendamentos.findByIdAndBarbeariaId(id, barbeariaId)
                .orElseThrow(() -> new RegraNegocioException("Agendamento não encontrado."));
    }

    private static void exigirAgendado(Agendamento a, String acao) {
        if (a.getStatus() != StatusAgendamento.AGENDADO) {
            throw new RegraNegocioException("Só dá para " + acao + " um agendamento que está como Agendado.");
        }
    }
}
