package com.barbermanager.web.web;

import com.barbermanager.web.seguranca.UsuarioLogado;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.web.bind.annotation.ControllerAdvice;
import org.springframework.web.bind.annotation.ModelAttribute;

/** Deixa o usuário logado disponível em todas as telas como ${eu}. */
@ControllerAdvice
public class DadosComuns {

    @ModelAttribute("eu")
    public UsuarioLogado eu(@AuthenticationPrincipal UsuarioLogado usuario) {
        return usuario;
    }
}
