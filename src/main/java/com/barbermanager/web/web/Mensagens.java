package com.barbermanager.web.web;

import com.barbermanager.web.servico.RegraNegocioException;
import org.springframework.web.servlet.mvc.support.RedirectAttributes;

/** Executa uma ação do formulário e guarda a mensagem de sucesso ou de erro para a próxima tela. */
final class Mensagens {

    private Mensagens() {
    }

    static boolean executar(RedirectAttributes ra, String sucesso, Runnable acao) {
        try {
            acao.run();
            if (sucesso != null) ra.addFlashAttribute("ok", sucesso);
            return true;
        } catch (RegraNegocioException e) {
            ra.addFlashAttribute("erro", e.getMessage());
            return false;
        }
    }
}
