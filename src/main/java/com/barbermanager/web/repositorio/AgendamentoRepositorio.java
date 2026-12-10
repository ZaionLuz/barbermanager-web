package com.barbermanager.web.repositorio;

import com.barbermanager.web.modelo.Agendamento;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;

import java.time.LocalDateTime;
import java.util.List;
import java.util.Optional;

public interface AgendamentoRepositorio extends JpaRepository<Agendamento, Long> {

    Optional<Agendamento> findByIdAndBarbeariaId(Long id, Long barbeariaId);

    List<Agendamento> findByBarbeariaIdAndInicioGreaterThanEqualAndInicioLessThanOrderByInicio(
            Long barbeariaId, LocalDateTime de, LocalDateTime ate);

    List<Agendamento> findByBarbeariaIdAndClienteIdOrderByInicioDesc(Long barbeariaId, Long clienteId);

    /** Agendamentos ativos do barbeiro que se sobrepõem ao intervalo [inicio, fim). */
    @Query("""
            select a from Agendamento a
             where a.barbeiro.id = :barbeiroId
               and a.status = com.barbermanager.web.modelo.StatusAgendamento.AGENDADO
               and a.inicio < :fim and a.fim > :inicio
               and (:ignorarId is null or a.id <> :ignorarId)""")
    List<Agendamento> conflitos(Long barbeiroId, LocalDateTime inicio, LocalDateTime fim, Long ignorarId);

    @Query("""
            select a from Agendamento a
             where a.barbeiro.id = :barbeiroId
               and a.status = com.barbermanager.web.modelo.StatusAgendamento.AGENDADO
               and a.inicio < :ate and a.fim > :de""")
    List<Agendamento> ocupadosDoBarbeiro(Long barbeiroId, LocalDateTime de, LocalDateTime ate);

    boolean existsByClienteId(Long clienteId);
    boolean existsByBarbeiroId(Long barbeiroId);
    boolean existsByServicoId(Long servicoId);
}
