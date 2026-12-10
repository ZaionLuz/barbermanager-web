package com.barbermanager.web.web;

import com.barbermanager.web.modelo.Agendamento;
import com.barbermanager.web.modelo.StatusAgendamento;
import com.barbermanager.web.seguranca.UsuarioLogado;
import com.barbermanager.web.servico.AgendaServico;
import com.barbermanager.web.servico.CatalogoServico;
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
import java.time.LocalTime;
import java.util.List;

/** Telas de clientes, barbeiros, serviços e dados da barbearia. */
@Controller
public class CadastrosController {

    private final CatalogoServico catalogo;
    private final AgendaServico agenda;

    public CadastrosController(CatalogoServico catalogo, AgendaServico agenda) {
        this.catalogo = catalogo;
        this.agenda = agenda;
    }

    // ---------- Clientes ----------

    @GetMapping("/painel/clientes")
    public String clientes(@AuthenticationPrincipal UsuarioLogado eu, @RequestParam(required = false) Long editar,
                           @RequestParam(required = false) String busca, Model model) {
        String b = busca == null ? "" : busca.trim().toLowerCase();
        String digitos = b.replaceAll("\\D", "");
        model.addAttribute("clientes", catalogo.clientes(eu.barbeariaId()).stream()
                .filter(c -> b.isEmpty() || c.getNome().toLowerCase().contains(b)
                        || (!digitos.isEmpty() && c.getTelefone().contains(digitos)))
                .toList());
        model.addAttribute("busca", busca);
        model.addAttribute("edicao", editar == null ? null : catalogo.cliente(eu.barbeariaId(), editar));
        return "painel/clientes";
    }

    @PostMapping("/painel/clientes")
    public String salvarCliente(@AuthenticationPrincipal UsuarioLogado eu, @RequestParam(required = false) Long id,
                                @RequestParam String nome, @RequestParam String telefone,
                                @RequestParam(required = false) String email, RedirectAttributes ra) {
        boolean ok = Mensagens.executar(ra, id == null ? "Cliente cadastrado." : "Cliente atualizado.",
                () -> catalogo.salvarCliente(eu.barbeariaId(), id, nome, telefone, email));
        return "redirect:/painel/clientes" + (!ok && id != null ? "?editar=" + id : "");
    }

    @PostMapping("/painel/clientes/{id}/excluir")
    public String excluirCliente(@AuthenticationPrincipal UsuarioLogado eu, @PathVariable Long id, RedirectAttributes ra) {
        Mensagens.executar(ra, "Cliente excluído.", () -> catalogo.excluirCliente(eu.barbeariaId(), id));
        return "redirect:/painel/clientes";
    }

    @GetMapping("/painel/clientes/{id}")
    public String historico(@AuthenticationPrincipal UsuarioLogado eu, @PathVariable Long id, Model model) {
        List<Agendamento> lista = agenda.doCliente(eu.barbeariaId(), id);
        List<Agendamento> concluidos = lista.stream().filter(a -> a.getStatus() == StatusAgendamento.CONCLUIDO).toList();
        model.addAttribute("cliente", catalogo.cliente(eu.barbeariaId(), id));
        model.addAttribute("agendamentos", lista);
        model.addAttribute("concluidos", concluidos.size());
        model.addAttribute("gasto", concluidos.stream().map(Agendamento::getValor).reduce(BigDecimal.ZERO, BigDecimal::add));
        model.addAttribute("ultimo", concluidos.isEmpty() ? null : concluidos.get(0).getInicio());
        return "painel/cliente";
    }

    // ---------- Barbeiros ----------

    @GetMapping("/painel/barbeiros")
    public String barbeiros(@AuthenticationPrincipal UsuarioLogado eu, @RequestParam(required = false) Long editar, Model model) {
        model.addAttribute("barbeiros", catalogo.barbeiros(eu.barbeariaId()));
        model.addAttribute("edicao", editar == null ? null : catalogo.barbeiro(eu.barbeariaId(), editar));
        return "painel/barbeiros";
    }

    @PostMapping("/painel/barbeiros")
    public String salvarBarbeiro(@AuthenticationPrincipal UsuarioLogado eu, @RequestParam(required = false) Long id,
                                 @RequestParam String nome, @RequestParam(required = false) String especialidade,
                                 RedirectAttributes ra) {
        Mensagens.executar(ra, id == null ? "Barbeiro cadastrado." : "Barbeiro atualizado.",
                () -> catalogo.salvarBarbeiro(eu.barbeariaId(), id, nome, especialidade));
        return "redirect:/painel/barbeiros";
    }

    @PostMapping("/painel/barbeiros/{id}/alternar")
    public String alternarBarbeiro(@AuthenticationPrincipal UsuarioLogado eu, @PathVariable Long id, RedirectAttributes ra) {
        Mensagens.executar(ra, "Situação do barbeiro atualizada.", () -> catalogo.alternarBarbeiro(eu.barbeariaId(), id));
        return "redirect:/painel/barbeiros";
    }

    @PostMapping("/painel/barbeiros/{id}/excluir")
    public String excluirBarbeiro(@AuthenticationPrincipal UsuarioLogado eu, @PathVariable Long id, RedirectAttributes ra) {
        Mensagens.executar(ra, null, () -> ra.addFlashAttribute("ok", catalogo.excluirBarbeiro(eu.barbeariaId(), id)
                ? "Barbeiro excluído." : "Esse barbeiro tem histórico, então foi inativado em vez de excluído."));
        return "redirect:/painel/barbeiros";
    }

    // ---------- Serviços ----------

    @GetMapping("/painel/servicos")
    public String servicos(@AuthenticationPrincipal UsuarioLogado eu, @RequestParam(required = false) Long editar, Model model) {
        model.addAttribute("servicos", catalogo.servicos(eu.barbeariaId()));
        model.addAttribute("edicao", editar == null ? null : catalogo.servico(eu.barbeariaId(), editar));
        return "painel/servicos";
    }

    @PostMapping("/painel/servicos")
    public String salvarServico(@AuthenticationPrincipal UsuarioLogado eu, @RequestParam(required = false) Long id,
                                @RequestParam String nome, @RequestParam String preco,
                                @RequestParam(required = false) Integer duracao, RedirectAttributes ra) {
        boolean ok = Mensagens.executar(ra, id == null ? "Serviço cadastrado." : "Serviço atualizado.",
                () -> catalogo.salvarServico(eu.barbeariaId(), id, nome, preco, duracao));
        return "redirect:/painel/servicos" + (!ok && id != null ? "?editar=" + id : "");
    }

    @PostMapping("/painel/servicos/{id}/alternar")
    public String alternarServico(@AuthenticationPrincipal UsuarioLogado eu, @PathVariable Long id, RedirectAttributes ra) {
        Mensagens.executar(ra, "Situação do serviço atualizada.", () -> catalogo.alternarServico(eu.barbeariaId(), id));
        return "redirect:/painel/servicos";
    }

    @PostMapping("/painel/servicos/{id}/excluir")
    public String excluirServico(@AuthenticationPrincipal UsuarioLogado eu, @PathVariable Long id, RedirectAttributes ra) {
        Mensagens.executar(ra, null, () -> ra.addFlashAttribute("ok", catalogo.excluirServico(eu.barbeariaId(), id)
                ? "Serviço excluído." : "Esse serviço já foi usado, então foi desativado em vez de excluído."));
        return "redirect:/painel/servicos";
    }

    // ---------- Barbearia ----------

    @GetMapping("/painel/barbearia")
    public String barbearia(@AuthenticationPrincipal UsuarioLogado eu, Model model) {
        model.addAttribute("barbearia", catalogo.barbearia(eu.barbeariaId()));
        return "painel/barbearia";
    }

    @PostMapping("/painel/barbearia")
    public String salvarBarbearia(@AuthenticationPrincipal UsuarioLogado eu, @RequestParam String nome,
                                  @RequestParam(required = false) String telefone,
                                  @RequestParam(required = false) @DateTimeFormat(pattern = "HH:mm") LocalTime abertura,
                                  @RequestParam(required = false) @DateTimeFormat(pattern = "HH:mm") LocalTime fechamento,
                                  @RequestParam(defaultValue = "false") boolean abreDomingo, RedirectAttributes ra) {
        Mensagens.executar(ra, "Dados da barbearia salvos.",
                () -> catalogo.salvarBarbearia(eu.barbeariaId(), nome, telefone, abertura, fechamento, abreDomingo));
        return "redirect:/painel/barbearia";
    }
}
