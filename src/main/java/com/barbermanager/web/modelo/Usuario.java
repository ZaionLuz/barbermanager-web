package com.barbermanager.web.modelo;

import jakarta.persistence.*;

/** Pessoa que entra no painel de uma barbearia. */
@Entity
public class Usuario {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(nullable = false, length = 100)
    private String nome;

    @Column(nullable = false, unique = true, length = 120)
    private String email;

    @Column(nullable = false, length = 100)
    private String senhaHash;

    @ManyToOne(optional = false, fetch = FetchType.LAZY)
    private Barbearia barbearia;

    protected Usuario() {
    }

    public Usuario(String nome, String email, String senhaHash, Barbearia barbearia) {
        this.nome = nome;
        this.email = email;
        this.senhaHash = senhaHash;
        this.barbearia = barbearia;
    }

    public Long getId() { return id; }
    public String getNome() { return nome; }
    public String getEmail() { return email; }
    public String getSenhaHash() { return senhaHash; }
    public Barbearia getBarbearia() { return barbearia; }
}
