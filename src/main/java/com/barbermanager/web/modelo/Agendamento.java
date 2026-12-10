package com.barbermanager.web.modelo;

import jakarta.persistence.*;

import java.math.BigDecimal;
import java.time.LocalDateTime;

@Entity
@Table(indexes = @Index(name = "idx_agendamento_barbeiro_inicio", columnList = "barbeiro_id, inicio"))
public class Agendamento {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @ManyToOne(optional = false, fetch = FetchType.LAZY)
    private Barbearia barbearia;

    @ManyToOne(optional = false)
    private Cliente cliente;

    @ManyToOne(optional = false)
    private Barbeiro barbeiro;

    @ManyToOne(optional = false)
    private Servico servico;

    @Column(nullable = false)
    private LocalDateTime inicio;

    /** Guardado para a checagem de conflito não depender da duração atual do serviço. */
    @Column(nullable = false)
    private LocalDateTime fim;

    /** Preço cobrado, congelado no momento do agendamento. */
    @Column(nullable = false, precision = 10, scale = 2)
    private BigDecimal valor;

    @Enumerated(EnumType.STRING)
    @Column(nullable = false, length = 12)
    private StatusAgendamento status = StatusAgendamento.AGENDADO;

    @Column(length = 255)
    private String observacao;

    /** true quando o próprio cliente marcou pelo link público. */
    @Column(nullable = false)
    private boolean online;

    protected Agendamento() {
    }

    public Agendamento(Barbearia barbearia, Cliente cliente, Barbeiro barbeiro, Servico servico,
                       LocalDateTime inicio, boolean online) {
        this.barbearia = barbearia;
        this.cliente = cliente;
        this.barbeiro = barbeiro;
        this.servico = servico;
        this.inicio = inicio;
        this.fim = inicio.plusMinutes(servico.getDuracaoMinutos());
        this.valor = servico.getPreco();
        this.online = online;
    }

    public Long getId() { return id; }
    public Barbearia getBarbearia() { return barbearia; }
    public Cliente getCliente() { return cliente; }
    public Barbeiro getBarbeiro() { return barbeiro; }
    public Servico getServico() { return servico; }
    public LocalDateTime getInicio() { return inicio; }
    public LocalDateTime getFim() { return fim; }
    public BigDecimal getValor() { return valor; }
    public StatusAgendamento getStatus() { return status; }
    public void setStatus(StatusAgendamento status) { this.status = status; }
    public String getObservacao() { return observacao; }
    public void setObservacao(String observacao) { this.observacao = observacao; }
    public boolean isOnline() { return online; }
}
