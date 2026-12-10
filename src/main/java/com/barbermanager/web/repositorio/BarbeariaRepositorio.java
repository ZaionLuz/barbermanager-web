package com.barbermanager.web.repositorio;

import com.barbermanager.web.modelo.Barbearia;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.Optional;

public interface BarbeariaRepositorio extends JpaRepository<Barbearia, Long> {
    Optional<Barbearia> findBySlug(String slug);
    boolean existsBySlug(String slug);
}
