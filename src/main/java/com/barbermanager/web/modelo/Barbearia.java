package com.barbermanager.web.modelo;

import jakarta.persistence.*;

import java.time.LocalTime;

/** Cada barbearia é um cliente do SaaS. Todos os outros dados pertencem a uma barbearia. */
@Entity
public class Barbearia {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(nullable = false, length = 100)
    private String nome;

    /** Parte do link público de agendamento: /b/{slug}. */
    @Column(nullable = false, unique = true, length = 60)
    private String slug;

    @Column(length = 11)
    private String telefone;

    @Column(nullable = false)
    private LocalTime abertura = LocalTime.of(8, 0);

    @Column(nullable = false)
    private LocalTime fechamento = LocalTime.of(20, 0);

    /** Abre aos domingos? De segunda a sábado sempre abre. */
    @Column(nullable = false)
    private boolean abreDomingo = false;

    protected Barbearia() {
    }

    public Barbearia(String nome, String slug) {
        this.nome = nome;
        this.slug = slug;
    }

    public Long getId() { return id; }
    public String getNome() { return nome; }
    public void setNome(String nome) { this.nome = nome; }
    public String getSlug() { return slug; }
    public String getTelefone() { return telefone; }
    public void setTelefone(String telefone) { this.telefone = telefone; }
    public LocalTime getAbertura() { return abertura; }
    public void setAbertura(LocalTime abertura) { this.abertura = abertura; }
    public LocalTime getFechamento() { return fechamento; }
    public void setFechamento(LocalTime fechamento) { this.fechamento = fechamento; }
    public boolean isAbreDomingo() { return abreDomingo; }
    public void setAbreDomingo(boolean abreDomingo) { this.abreDomingo = abreDomingo; }
}
