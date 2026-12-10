package com.barbermanager.web.web;

import com.barbermanager.web.modelo.Agendamento;
import com.barbermanager.web.modelo.Barbearia;
import com.barbermanager.web.modelo.Barbeiro;
import com.barbermanager.web.modelo.Servico;
import com.barbermanager.web.repositorio.BarbeariaRepositorio;
import com.barbermanager.web.servico.AgendaServico;
import com.barbermanager.web.servico.CatalogoServico;
import com.barbermanager.web.servico.RegraNegocioException;
import org.springframework.format.annotation.DateTimeFormat;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Controller;
import org.springframework.ui.Model;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.server.ResponseStatusException;

import java.time.LocalDate;
import java.time.LocalDateTime;
import java.time.LocalTime;
import java.util.ArrayList;
import java.util.List;

/**
 * Página pública da barbearia (/b/{slug}): o cliente escolhe serviço, barbeiro, dia e horário
 * e marca sozinho pelo celular, sem precisar de conta.
 */
@Controller
public class PublicoController {

    private final BarbeariaRepositorio barbearias;
    private final CatalogoServico catalogo;
    private final AgendaServico agenda;

    public PublicoController(BarbeariaRepositorio barbearias, CatalogoServico catalogo, AgendaServico agenda) {
        this.barbearias = barbearias;
        this.catalogo = catalogo;
        this.agenda = agenda;
    }

    @GetMapping("/b/{slug}")
    public String pagina(@PathVariable String slug,
                         @RequestParam(required = false) Long servico,
                         @RequestParam(required = false) Long barbeiro,
                         @RequestParam(required = false) @DateTimeFormat(iso = DateTimeFormat.ISO.DATE) LocalDate dia,
                         @RequestParam(required = false) @DateTimeFormat(pattern = "HH:mm") LocalTime hora,
                         Model model) {
        Barbearia b = barbearia(slug);
        Long id = b.getId();
        model.addAttribute("barbearia", b);
        model.addAttribute("servicos", catalogo.servicosAtivos(id));
        model.addAttribute("barbeiros", catalogo.barbeirosAtivos(id));

        Servico s = servico == null ? null : catalogo.servicosAtivos(id).stream()
                .filter(x -> x.getId().equals(servico)).findFirst().orElse(null);
        Barbeiro br = barbeiro == null ? null : catalogo.barbeirosAtivos(id).stream()
                .filter(x -> x.getId().equals(barbeiro)).findFirst().orElse(null);
        model.addAttribute("servico", s);
        model.addAttribute("barbeiro", br);

        if (s != null && br != null) {
            LocalDate hoje = agenda.agora().toLocalDate();
            List<LocalDate> dias = new ArrayList<>();
            for (int i = 0; i < 14; i++) {
                LocalDate d = hoje.plusDays(i);
                if (agenda.abre(b, d)) dias.add(d);
            }
            LocalDate escolhido = dia != null && !dia.isBefore(hoje) && !dia.isAfter(hoje.plusDays(AgendaServico.DIAS_ONLINE))
                    ? dia : (dias.isEmpty() ? hoje : dias.get(0));
            List<LocalTime> livres = agenda.horariosLivres(id, br.getId(), s.getId(), escolhido);
            model.addAttribute("dias", dias);
            model.addAttribute("dia", escolhido);
            model.addAttribute("horarios", livres);
            model.addAttribute("hora", hora != null && livres.contains(hora) ? hora : null);
        }
        return "publico/agendar";
    }

    @PostMapping("/b/{slug}")
    public String agendar(@PathVariable String slug, @RequestParam Long servico, @RequestParam Long barbeiro,
                          @RequestParam @DateTimeFormat(iso = DateTimeFormat.ISO.DATE) LocalDate dia,
                          @RequestParam @DateTimeFormat(pattern = "HH:mm") LocalTime hora,
                          @RequestParam String nome, @RequestParam String telefone, Model model) {
        Barbearia b = barbearia(slug);
        try {
            Agendamento a = agenda.agendarOnline(b.getId(), nome, telefone, barbeiro, servico, LocalDateTime.of(dia, hora));
            model.addAttribute("barbearia", b);
            model.addAttribute("a", a);
            return "publico/confirmado";
        } catch (RegraNegocioException e) {
            model.addAttribute("erroAgendar", e.getMessage());
            model.addAttribute("nome", nome);
            model.addAttribute("telefone", telefone);
            return pagina(slug, servico, barbeiro, dia, hora, model);
        }
    }

    private Barbearia barbearia(String slug) {
        return barbearias.findBySlug(slug)
                .orElseThrow(() -> new ResponseStatusException(HttpStatus.NOT_FOUND, "Barbearia não encontrada"));
    }
}
