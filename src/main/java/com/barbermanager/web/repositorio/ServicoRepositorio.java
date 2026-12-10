package com.barbermanager.web.repositorio;

import com.barbermanager.web.modelo.Servico;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;
import java.util.Optional;

public interface ServicoRepositorio extends JpaRepository<Servico, Long> {
    List<Servico> findByBarbeariaIdOrderByNome(Long barbeariaId);
    List<Servico> findByBarbeariaIdAndAtivoTrueOrderByNome(Long barbeariaId);
    Optional<Servico> findByIdAndBarbeariaId(Long id, Long barbeariaId);
    boolean existsByBarbeariaIdAndNomeIgnoreCaseAndIdNot(Long barbeariaId, String nome, Long id);
}
