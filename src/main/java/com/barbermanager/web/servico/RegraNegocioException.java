package com.barbermanager.web.servico;

/** Erro causado por dado ou ação inválida do usuário. A mensagem é mostrada na tela. */
public class RegraNegocioException extends RuntimeException {
    public RegraNegocioException(String mensagem) {
        super(mensagem);
    }
}
