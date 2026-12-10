package com.barbermanager.web.servico;

import com.barbermanager.web.modelo.Barbearia;
import com.barbermanager.web.modelo.Barbeiro;
import com.barbermanager.web.modelo.Servico;
import com.barbermanager.web.modelo.Usuario;
import com.barbermanager.web.repositorio.BarbeariaRepositorio;
import com.barbermanager.web.repositorio.BarbeiroRepositorio;
import com.barbermanager.web.repositorio.ServicoRepositorio;
import com.barbermanager.web.repositorio.UsuarioRepositorio;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.math.BigDecimal;
import java.text.Normalizer;

/** Cria uma barbearia nova com o usuário dono, um barbeiro e serviços iniciais para já começar a usar. */
@Service
public class CadastroServico {

    private final BarbeariaRepositorio barbearias;
    private final UsuarioRepositorio usuarios;
    private final BarbeiroRepositorio barbeiros;
    private final ServicoRepositorio servicos;
    private final PasswordEncoder codificador;

    public CadastroServico(BarbeariaRepositorio barbearias, UsuarioRepositorio usuarios, BarbeiroRepositorio barbeiros,
                           ServicoRepositorio servicos, PasswordEncoder codificador) {
        this.barbearias = barbearias;
        this.usuarios = usuarios;
        this.barbeiros = barbeiros;
        this.servicos = servicos;
        this.codificador = codificador;
    }

    @Transactional
    public Barbearia cadastrar(String nomeBarbearia, String seuNome, String email, String senha) {
        String nomeB = Validacao.texto(nomeBarbearia, 3, 100, "O nome da barbearia");
        String nome = Validacao.texto(seuNome, 3, 100, "Seu nome");
        String mail = Validacao.email(email, true);
        if (senha == null || senha.length() < 8) {
            throw new RegraNegocioException("A senha precisa ter pelo menos 8 caracteres.");
        }
        if (usuarios.existsByEmailIgnoreCase(mail)) {
            throw new RegraNegocioException("Já existe uma conta com esse e-mail.");
        }
        Barbearia barbearia = barbearias.save(new Barbearia(nomeB, slugLivre(nomeB)));
        usuarios.save(new Usuario(nome, mail, codificador.encode(senha), barbearia));
        barbeiros.save(new Barbeiro(barbearia, nome, null));
        servicos.save(new Servico(barbearia, "Corte", new BigDecimal("35.00"), 30));
        servicos.save(new Servico(barbearia, "Barba", new BigDecimal("25.00"), 20));
        servicos.save(new Servico(barbearia, "Corte + barba", new BigDecimal("55.00"), 50));
        return barbearia;
    }

    /** "Barbearia do Zé" vira "barbearia-do-ze"; se já existir, "barbearia-do-ze-2" e assim por diante. */
    String slugLivre(String nome) {
        String base = Normalizer.normalize(nome, Normalizer.Form.NFD).replaceAll("\\p{M}", "")
                .toLowerCase().replaceAll("[^a-z0-9]+", "-").replaceAll("(^-|-$)", "");
        if (base.isEmpty()) base = "barbearia";
        if (base.length() > 50) base = base.substring(0, 50).replaceAll("-$", "");
        String slug = base;
        for (int i = 2; barbearias.existsBySlug(slug); i++) {
            slug = base + "-" + i;
        }
        return slug;
    }
}
