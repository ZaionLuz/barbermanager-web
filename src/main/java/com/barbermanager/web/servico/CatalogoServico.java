package com.barbermanager.web.servico;

import com.barbermanager.web.modelo.Barbearia;
import com.barbermanager.web.modelo.Barbeiro;
import com.barbermanager.web.modelo.Cliente;
import com.barbermanager.web.modelo.Servico;
import com.barbermanager.web.repositorio.AgendamentoRepositorio;
import com.barbermanager.web.repositorio.BarbeariaRepositorio;
import com.barbermanager.web.repositorio.BarbeiroRepositorio;
import com.barbermanager.web.repositorio.ClienteRepositorio;
import com.barbermanager.web.repositorio.ServicoRepositorio;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.LocalTime;
import java.util.List;

/**
 * Cadastros da barbearia: clientes, barbeiros, serviços e o horário de funcionamento.
 * Todo método recebe o id da barbearia logada e só enxerga os dados dela.
 */
@Service
@Transactional
public class CatalogoServico {

    private final BarbeariaRepositorio barbearias;
    private final ClienteRepositorio clientes;
    private final BarbeiroRepositorio barbeiros;
    private final ServicoRepositorio servicos;
    private final AgendamentoRepositorio agendamentos;

    public CatalogoServico(BarbeariaRepositorio barbearias, ClienteRepositorio clientes, BarbeiroRepositorio barbeiros,
                           ServicoRepositorio servicos, AgendamentoRepositorio agendamentos) {
        this.barbearias = barbearias;
        this.clientes = clientes;
        this.barbeiros = barbeiros;
        this.servicos = servicos;
        this.agendamentos = agendamentos;
    }

    // ---------- Barbearia ----------

    @Transactional(readOnly = true)
    public Barbearia barbearia(Long barbeariaId) {
        return barbearias.findById(barbeariaId).orElseThrow(() -> new RegraNegocioException("Barbearia não encontrada."));
    }

    public void salvarBarbearia(Long barbeariaId, String nome, String telefone, LocalTime abertura,
                                LocalTime fechamento, boolean abreDomingo) {
        Barbearia b = barbearia(barbeariaId);
        if (abertura == null || fechamento == null || !abertura.isBefore(fechamento)) {
            throw new RegraNegocioException("O horário de abertura precisa ser antes do fechamento.");
        }
        b.setNome(Validacao.texto(nome, 3, 100, "O nome da barbearia"));
        b.setTelefone(telefone == null || telefone.isBlank() ? null : Validacao.telefone(telefone));
        b.setAbertura(abertura);
        b.setFechamento(fechamento);
        b.setAbreDomingo(abreDomingo);
    }

    // ---------- Clientes ----------

    @Transactional(readOnly = true)
    public List<Cliente> clientes(Long barbeariaId) {
        return clientes.findByBarbeariaIdOrderByNome(barbeariaId);
    }

    @Transactional(readOnly = true)
    public Cliente cliente(Long barbeariaId, Long id) {
        return clientes.findByIdAndBarbeariaId(id, barbeariaId)
                .orElseThrow(() -> new RegraNegocioException("Cliente não encontrado."));
    }

    public Cliente salvarCliente(Long barbeariaId, Long id, String nome, String telefone, String email) {
        String n = Validacao.texto(nome, 3, 100, "O nome");
        String tel = Validacao.telefone(telefone);
        String mail = Validacao.email(email, false);
        clientes.findByBarbeariaIdAndTelefone(barbeariaId, tel)
                .filter(outro -> !outro.getId().equals(id))
                .ifPresent(outro -> {
                    throw new RegraNegocioException("Já existe um cliente com esse telefone: " + outro.getNome() + ".");
                });
        if (id == null) {
            return clientes.save(new Cliente(barbearia(barbeariaId), n, tel, mail));
        }
        Cliente c = cliente(barbeariaId, id);
        c.setNome(n);
        c.setTelefone(tel);
        c.setEmail(mail);
        return c;
    }

    /** Usado no agendamento online: acha o cliente pelo telefone ou cria um novo. */
    public Cliente clientePorTelefone(Long barbeariaId, String nome, String telefone) {
        String tel = Validacao.telefone(telefone);
        String n = Validacao.texto(nome, 3, 100, "O nome");
        return clientes.findByBarbeariaIdAndTelefone(barbeariaId, tel)
                .orElseGet(() -> clientes.save(new Cliente(barbearia(barbeariaId), n, tel, null)));
    }

    public void excluirCliente(Long barbeariaId, Long id) {
        Cliente c = cliente(barbeariaId, id);
        if (agendamentos.existsByClienteId(c.getId())) {
            throw new RegraNegocioException("Esse cliente tem agendamentos e não pode ser excluído.");
        }
        clientes.delete(c);
    }

    // ---------- Barbeiros ----------

    @Transactional(readOnly = true)
    public List<Barbeiro> barbeiros(Long barbeariaId) {
        return barbeiros.findByBarbeariaIdOrderByNome(barbeariaId);
    }

    @Transactional(readOnly = true)
    public List<Barbeiro> barbeirosAtivos(Long barbeariaId) {
        return barbeiros.findByBarbeariaIdAndAtivoTrueOrderByNome(barbeariaId);
    }

    @Transactional(readOnly = true)
    public Barbeiro barbeiro(Long barbeariaId, Long id) {
        return barbeiros.findByIdAndBarbeariaId(id, barbeariaId)
                .orElseThrow(() -> new RegraNegocioException("Barbeiro não encontrado."));
    }

    public Barbeiro salvarBarbeiro(Long barbeariaId, Long id, String nome, String especialidade) {
        String n = Validacao.texto(nome, 3, 100, "O nome");
        String esp = Validacao.opcional(especialidade, 80, "A especialidade");
        if (id == null) {
            return barbeiros.save(new Barbeiro(barbearia(barbeariaId), n, esp));
        }
        Barbeiro b = barbeiro(barbeariaId, id);
        b.setNome(n);
        b.setEspecialidade(esp);
        return b;
    }

    public void alternarBarbeiro(Long barbeariaId, Long id) {
        Barbeiro b = barbeiro(barbeariaId, id);
        b.setAtivo(!b.isAtivo());
    }

    /** Barbeiro com histórico é só inativado, para não perder o faturamento dele. */
    public boolean excluirBarbeiro(Long barbeariaId, Long id) {
        Barbeiro b = barbeiro(barbeariaId, id);
        if (agendamentos.existsByBarbeiroId(b.getId())) {
            b.setAtivo(false);
            return false;
        }
        barbeiros.delete(b);
        return true;
    }

    // ---------- Serviços ----------

    @Transactional(readOnly = true)
    public List<Servico> servicos(Long barbeariaId) {
        return servicos.findByBarbeariaIdOrderByNome(barbeariaId);
    }

    @Transactional(readOnly = true)
    public List<Servico> servicosAtivos(Long barbeariaId) {
        return servicos.findByBarbeariaIdAndAtivoTrueOrderByNome(barbeariaId);
    }

    @Transactional(readOnly = true)
    public Servico servico(Long barbeariaId, Long id) {
        return servicos.findByIdAndBarbeariaId(id, barbeariaId)
                .orElseThrow(() -> new RegraNegocioException("Serviço não encontrado."));
    }

    public Servico salvarServico(Long barbeariaId, Long id, String nome, String preco, Integer duracao) {
        String n = Validacao.texto(nome, 2, 80, "O nome do serviço");
        if (servicos.existsByBarbeariaIdAndNomeIgnoreCaseAndIdNot(barbeariaId, n, id == null ? -1L : id)) {
            throw new RegraNegocioException("Já existe um serviço com esse nome.");
        }
        if (duracao == null || duracao < 5 || duracao > 240) {
            throw new RegraNegocioException("A duração precisa ficar entre 5 e 240 minutos.");
        }
        if (id == null) {
            return servicos.save(new Servico(barbearia(barbeariaId), n, Validacao.preco(preco), duracao));
        }
        Servico s = servico(barbeariaId, id);
        s.setNome(n);
        s.setPreco(Validacao.preco(preco));
        s.setDuracaoMinutos(duracao);
        return s;
    }

    public void alternarServico(Long barbeariaId, Long id) {
        Servico s = servico(barbeariaId, id);
        s.setAtivo(!s.isAtivo());
    }

    /** Serviço já usado em agendamentos é só desativado. */
    public boolean excluirServico(Long barbeariaId, Long id) {
        Servico s = servico(barbeariaId, id);
        if (agendamentos.existsByServicoId(s.getId())) {
            s.setAtivo(false);
            return false;
        }
        servicos.delete(s);
        return true;
    }
}
