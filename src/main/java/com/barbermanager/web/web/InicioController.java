package com.barbermanager.web.web;

import com.barbermanager.web.seguranca.UsuarioLogado;
import com.barbermanager.web.servico.CadastroServico;
import com.barbermanager.web.servico.RegraNegocioException;
import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServletRequest;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.stereotype.Controller;
import org.springframework.ui.Model;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestParam;

@Controller
public class InicioController {

    private final CadastroServico cadastro;

    public InicioController(CadastroServico cadastro) {
        this.cadastro = cadastro;
    }

    @GetMapping("/")
    public String inicio() {
        return "inicio";
    }

    @GetMapping("/entrar")
    public String entrar(@AuthenticationPrincipal UsuarioLogado eu) {
        return eu != null ? "redirect:/painel" : "entrar";
    }

    @GetMapping("/cadastro")
    public String cadastro(@AuthenticationPrincipal UsuarioLogado eu) {
        return eu != null ? "redirect:/painel" : "cadastro";
    }

    @PostMapping("/cadastro")
    public String cadastrar(@RequestParam String barbearia, @RequestParam String nome, @RequestParam String email,
                            @RequestParam String senha, HttpServletRequest request, Model model) {
        try {
            cadastro.cadastrar(barbearia, nome, email, senha);
        } catch (RegraNegocioException e) {
            model.addAttribute("erro", e.getMessage());
            model.addAttribute("barbearia", barbearia);
            model.addAttribute("nome", nome);
            model.addAttribute("email", email);
            return "cadastro";
        }
        try {
            request.login(email.trim(), senha);
        } catch (ServletException e) {
            return "redirect:/entrar";
        }
        return "redirect:/painel?bemvindo";
    }
}
