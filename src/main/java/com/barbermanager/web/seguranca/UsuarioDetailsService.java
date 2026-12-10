package com.barbermanager.web.seguranca;

import com.barbermanager.web.modelo.Usuario;
import com.barbermanager.web.repositorio.UsuarioRepositorio;
import org.springframework.security.core.userdetails.UserDetailsService;
import org.springframework.security.core.userdetails.UsernameNotFoundException;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class UsuarioDetailsService implements UserDetailsService {

    private final UsuarioRepositorio usuarios;

    public UsuarioDetailsService(UsuarioRepositorio usuarios) {
        this.usuarios = usuarios;
    }

    @Override
    @Transactional(readOnly = true)
    public UsuarioLogado loadUserByUsername(String email) {
        Usuario u = usuarios.findByEmailIgnoreCase(email.trim())
                .orElseThrow(() -> new UsernameNotFoundException("E-mail ou senha incorretos."));
        return new UsuarioLogado(u.getId(), u.getNome(), u.getEmail(), u.getSenhaHash(),
                u.getBarbearia().getId(), u.getBarbearia().getNome(), u.getBarbearia().getSlug());
    }
}
