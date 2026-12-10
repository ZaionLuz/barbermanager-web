package com.barbermanager.web.seguranca;

import org.springframework.security.core.GrantedAuthority;
import org.springframework.security.core.authority.SimpleGrantedAuthority;
import org.springframework.security.core.userdetails.UserDetails;

import java.util.Collection;
import java.util.List;

/** Quem está logado e de qual barbearia. Todo acesso a dados no painel usa {@link #barbeariaId()}. */
public record UsuarioLogado(Long id, String nome, String email, String senhaHash,
                            Long barbeariaId, String barbeariaNome, String slug) implements UserDetails {

    @Override public Collection<? extends GrantedAuthority> getAuthorities() { return List.of(new SimpleGrantedAuthority("ROLE_DONO")); }
    @Override public String getPassword() { return senhaHash; }
    @Override public String getUsername() { return email; }
}
