package com.barbermanager.web.servico;

import com.barbermanager.web.modelo.Agendamento;
import org.springframework.stereotype.Service;

import java.math.BigDecimal;
import java.math.RoundingMode;
import java.time.LocalDate;
import java.util.Comparator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/** Faturamento de um período. Só atendimentos concluídos entram no dinheiro. */
@Service
public class RelatorioServico {

    private final AgendaServico agenda;

    public RelatorioServico(AgendaServico agenda) {
        this.agenda = agenda;
    }

    public record Linha(String nome, int atendimentos, BigDecimal total) {}

    public record Relatorio(LocalDate de, LocalDate ate, int agendados, int concluidos, int cancelados,
                            int online, BigDecimal faturamento, BigDecimal ticketMedio,
                            List<Linha> porBarbeiro, List<Linha> porServico) {}

    public Relatorio gerar(Long barbeariaId, LocalDate de, LocalDate ate) {
        if (de == null || ate == null) throw new RegraNegocioException("Informe o período.");
        if (ate.isBefore(de)) throw new RegraNegocioException("A data final precisa ser depois da inicial.");
        if (de.plusYears(2).isBefore(ate)) throw new RegraNegocioException("Escolha um período de até 2 anos.");

        int agendados = 0, concluidos = 0, cancelados = 0, online = 0;
        BigDecimal faturamento = BigDecimal.ZERO;
        Map<String, Linha> porBarbeiro = new LinkedHashMap<>();
        Map<String, Linha> porServico = new LinkedHashMap<>();
        for (Agendamento a : agenda.doPeriodo(barbeariaId, de, ate)) {
            if (a.isOnline()) online++;
            switch (a.getStatus()) {
                case AGENDADO -> agendados++;
                case CANCELADO -> cancelados++;
                case CONCLUIDO -> {
                    concluidos++;
                    faturamento = faturamento.add(a.getValor());
                    somar(porBarbeiro, a.getBarbeiro().getNome(), a.getValor());
                    somar(porServico, a.getServico().getNome(), a.getValor());
                }
            }
        }
        BigDecimal ticket = concluidos == 0 ? BigDecimal.ZERO
                : faturamento.divide(BigDecimal.valueOf(concluidos), 2, RoundingMode.HALF_UP);
        return new Relatorio(de, ate, agendados, concluidos, cancelados, online, faturamento, ticket,
                ordenar(porBarbeiro), ordenar(porServico));
    }

    private static void somar(Map<String, Linha> mapa, String nome, BigDecimal valor) {
        mapa.merge(nome, new Linha(nome, 1, valor),
                (x, y) -> new Linha(nome, x.atendimentos() + 1, x.total().add(valor)));
    }

    private static List<Linha> ordenar(Map<String, Linha> mapa) {
        return mapa.values().stream().sorted(Comparator.comparing(Linha::total).reversed()).toList();
    }
}
