package com.barbermanager.web.modelo;

import jakarta.persistence.*;

import java.math.BigDecimal;

@Entity
@Table(uniqueConstraints = @UniqueConstraint(name = "uk_servico_nome", columnNames = {"barbearia_id", "nome"}))
public class Servico {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @ManyToOne(optional = false, fetch = FetchType.LAZY)
    private Barbearia barbearia;

    @Column(nullable = false, length = 80)
    private String nome;

    @Column(nullable = false, precision = 10, scale = 2)
    private BigDecimal preco;

    @Column(nullable = false)
    private int duracaoMinutos;

    /** Serviço inativo some do agendamento online, mas continua nos relatórios. */
    @Column(nullable = false)
    private boolean ativo = true;

    protected Servico() {
    }

    public Servico(Barbearia barbearia, String nome, BigDecimal preco, int duracaoMinutos) {
        this.barbearia = barbearia;
        this.nome = nome;
        this.preco = preco;
        this.duracaoMinutos = duracaoMinutos;
    }

    public Long getId() { return id; }
    public Barbearia getBarbearia() { return barbearia; }
    public String getNome() { return nome; }
    public void setNome(String nome) { this.nome = nome; }
    public BigDecimal getPreco() { return preco; }
    public void setPreco(BigDecimal preco) { this.preco = preco; }
    public int getDuracaoMinutos() { return duracaoMinutos; }
    public void setDuracaoMinutos(int duracaoMinutos) { this.duracaoMinutos = duracaoMinutos; }
    public boolean isAtivo() { return ativo; }
    public void setAtivo(boolean ativo) { this.ativo = ativo; }
}
