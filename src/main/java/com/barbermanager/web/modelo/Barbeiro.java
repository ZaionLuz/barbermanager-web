package com.barbermanager.web.modelo;

import jakarta.persistence.*;

@Entity
public class Barbeiro {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @ManyToOne(optional = false, fetch = FetchType.LAZY)
    private Barbearia barbearia;

    @Column(nullable = false, length = 100)
    private String nome;

    @Column(length = 80)
    private String especialidade;

    @Column(nullable = false)
    private boolean ativo = true;

    protected Barbeiro() {
    }

    public Barbeiro(Barbearia barbearia, String nome, String especialidade) {
        this.barbearia = barbearia;
        this.nome = nome;
        this.especialidade = especialidade;
    }

    public Long getId() { return id; }
    public Barbearia getBarbearia() { return barbearia; }
    public String getNome() { return nome; }
    public void setNome(String nome) { this.nome = nome; }
    public String getEspecialidade() { return especialidade; }
    public void setEspecialidade(String especialidade) { this.especialidade = especialidade; }
    public boolean isAtivo() { return ativo; }
    public void setAtivo(boolean ativo) { this.ativo = ativo; }
}
