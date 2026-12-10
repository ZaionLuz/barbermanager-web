package com.barbermanager.web.web;

import com.barbermanager.web.modelo.Agendamento;
import com.barbermanager.web.modelo.StatusAgendamento;
import com.barbermanager.web.seguranca.UsuarioLogado;
import com.barbermanager.web.servico.AgendaServico;
import com.barbermanager.web.servico.CatalogoServico;
import com.barbermanager.web.servico.RegraNegocioException;
import org.springframework.format.annotation.DateTimeFormat;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.stereotype.Controller;
import org.springframework.ui.Model;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.servlet.mvc.support.RedirectAttributes;

import java.math.BigDecimal;
import java.time.LocalDate;
import java.time.LocalDateTime;
import java.time.LocalTime;
import java.util.List;

/** Agenda do dia: a tela principal do barbeiro. */
@Controller
public class PainelController {

    private final AgendaServico agenda;
    private final CatalogoServico catalogo;

    public PainelController(AgendaServico agenda, CatalogoServico catalogo) {
        this.agenda = agenda;
        this.catalogo = catalogo;
    }

    @GetMapping("/painel")
    public String painel(@AuthenticationPrincipal UsuarioLogado eu,
                         @RequestParam(required = false) @DateTimeFormat(iso = DateTimeFormat.ISO.DATE) LocalDate dia,
                         Model model) {
        LocalDate hoje = agenda.agora().toLocalDate();
        LocalDate d = dia == null ? hoje : dia;
        List<Agendamento> lista = agenda.doDia(eu.barbeariaId(), d);
        BigDecimal previsto = lista.stream().filter(a -> a.getStatus() != StatusAgendamento.CANCELADO)
                .map(Agendamento::getValor).reduce(BigDecimal.ZERO, BigDecimal::add);
        model.addAttribute("dia", d);
        model.addAttribute("hoje", hoje);
        model.addAttribute("agora", agenda.agora());
        model.addAttribute("abre", agenda.abre(catalogo.barbearia(eu.barbeariaId()), d));
        model.addAttribute("agendamentos", lista);
        model.addAttribute("ativos", lista.stream().filter(a -> a.getStatus() != StatusAgendamento.CANCELADO).count());
        model.addAttribute("previsto", previsto);
        model.addAttribute("clientes", catalogo.clientes(eu.barbeariaId()));
        model.addAttribute("barbeiros", catalogo.barbeirosAtivos(eu.barbeariaId()));
        model.addAttribute("servicos", catalogo.servicosAtivos(eu.barbeariaId()));
        return "painel/agenda";
    }

    @PostMapping("/painel/agendamentos")
    public String agendar(@AuthenticationPrincipal UsuarioLogado eu,
                          @RequestParam(required = false) Long clienteId,
                          @RequestParam(required = false) String novoNome,
                          @RequestParam(required = false) String novoTelefone,
                          @RequestParam(required = false) Long barbeiroId,
                          @RequestParam(required = false) Long servicoId,
                          @RequestParam(required = false) @DateTimeFormat(iso = DateTimeFormat.ISO.DATE) LocalDate data,
                          @RequestParam(required = false) @DateTimeFormat(pattern = "HH:mm") LocalTime hora,
                          @RequestParam(required = false) String observacao,
                          RedirectAttributes ra) {
        Mensagens.executar(ra, "Agendamento criado.", () -> {
            Long cliente = clienteId;
            if (cliente == null) {
                if (novoNome == null || novoNome.isBlank()) {
                    throw new RegraNegocioException("Escolha um cliente ou cadastre um novo.");
                }
                cliente = catalogo.clientePorTelefone(eu.barbeariaId(), novoNome, novoTelefone).getId();
            }
            LocalDateTime inicio = data == null || hora == null ? null : LocalDateTime.of(data, hora);
            agenda.agendar(eu.barbeariaId(), cliente, barbeiroId, servicoId, inicio, observacao);
        });
        return "redirect:/painel" + (data == null ? "" : "?dia=" + data);
    }

    @PostMapping("/painel/agendamentos/{id}/{acao}")
    public String acao(@AuthenticationPrincipal UsuarioLogado eu, @PathVariable Long id, @PathVariable String acao,
                       @RequestParam(required = false) String dia, RedirectAttributes ra) {
        switch (acao) {
            case "concluir" -> Mensagens.executar(ra, "Atendimento concluído.", () -> agenda.concluir(eu.barbeariaId(), id));
            case "cancelar" -> Mensagens.executar(ra, "Agendamento cancelado.", () -> agenda.cancelar(eu.barbeariaId(), id));
            case "excluir" -> Mensagens.executar(ra, "Agendamento excluído.", () -> agenda.excluir(eu.barbeariaId(), id));
            default -> ra.addFlashAttribute("erro", "Ação desconhecida.");
        }
        return "redirect:/painel" + (dia == null || !dia.matches("\\d{4}-\\d{2}-\\d{2}") ? "" : "?dia=" + dia);
    }
}
