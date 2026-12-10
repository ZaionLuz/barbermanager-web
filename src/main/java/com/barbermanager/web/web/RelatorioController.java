package com.barbermanager.web.web;

import com.barbermanager.web.seguranca.UsuarioLogado;
import com.barbermanager.web.servico.AgendaServico;
import com.barbermanager.web.servico.RegraNegocioException;
import com.barbermanager.web.servico.RelatorioServico;
import org.springframework.format.annotation.DateTimeFormat;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.stereotype.Controller;
import org.springframework.ui.Model;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestParam;

import java.time.LocalDate;

@Controller
public class RelatorioController {

    private final RelatorioServico relatorios;
    private final AgendaServico agenda;

    public RelatorioController(RelatorioServico relatorios, AgendaServico agenda) {
        this.relatorios = relatorios;
        this.agenda = agenda;
    }

    @GetMapping("/painel/relatorio")
    public String relatorio(@AuthenticationPrincipal UsuarioLogado eu,
                            @RequestParam(required = false) @DateTimeFormat(iso = DateTimeFormat.ISO.DATE) LocalDate de,
                            @RequestParam(required = false) @DateTimeFormat(iso = DateTimeFormat.ISO.DATE) LocalDate ate,
                            Model model) {
        LocalDate hoje = agenda.agora().toLocalDate();
        LocalDate inicio = de == null ? hoje.withDayOfMonth(1) : de;
        LocalDate fim = ate == null ? hoje : ate;
        model.addAttribute("de", inicio);
        model.addAttribute("ate", fim);
        model.addAttribute("hoje", hoje);
        try {
            model.addAttribute("r", relatorios.gerar(eu.barbeariaId(), inicio, fim));
        } catch (RegraNegocioException e) {
            model.addAttribute("erro", e.getMessage());
        }
        return "painel/relatorio";
    }
}
