package com.barbermanager.web.modelo;

public enum StatusAgendamento {
    AGENDADO("Agendado"), CONCLUIDO("Concluído"), CANCELADO("Cancelado");

    private final String rotulo;

    StatusAgendamento(String rotulo) {
        this.rotulo = rotulo;
    }

    public String getRotulo() { return rotulo; }
}
