package com.barbermanager.web.repositorio;

import com.barbermanager.web.modelo.Cliente;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;
import java.util.Optional;

public interface ClienteRepositorio extends JpaRepository<Cliente, Long> {
    List<Cliente> findByBarbeariaIdOrderByNome(Long barbeariaId);
    Optional<Cliente> findByIdAndBarbeariaId(Long id, Long barbeariaId);
    Optional<Cliente> findByBarbeariaIdAndTelefone(Long barbeariaId, String telefone);
}
