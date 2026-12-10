package com.barbermanager.web.repositorio;

import com.barbermanager.web.modelo.Barbeiro;
import jakarta.persistence.LockModeType;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Lock;
import org.springframework.data.jpa.repository.Query;

import java.util.List;
import java.util.Optional;

public interface BarbeiroRepositorio extends JpaRepository<Barbeiro, Long> {
    List<Barbeiro> findByBarbeariaIdOrderByNome(Long barbeariaId);
    List<Barbeiro> findByBarbeariaIdAndAtivoTrueOrderByNome(Long barbeariaId);
    Optional<Barbeiro> findByIdAndBarbeariaId(Long id, Long barbeariaId);

    /** Trava a linha do barbeiro até o fim da transação: dois agendamentos simultâneos para ele esperam um pelo outro. */
    @Lock(LockModeType.PESSIMISTIC_WRITE)
    @Query("select b from Barbeiro b where b.id = :id")
    Optional<Barbeiro> travar(Long id);
}
