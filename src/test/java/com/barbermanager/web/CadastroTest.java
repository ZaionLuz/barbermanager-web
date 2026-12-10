package com.barbermanager.web;

import com.barbermanager.web.servico.CadastroServico;
import com.barbermanager.web.servico.RegraNegocioException;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.transaction.annotation.Transactional;

import static org.junit.jupiter.api.Assertions.*;

@SpringBootTest
@Transactional
class CadastroTest {

    @Autowired CadastroServico cadastro;

    @Test
    void geraLinkSemAcentoEUnico() {
        assertEquals("barbearia-do-ze", cadastro.cadastrar("Barbearia do Zé", "Zé Silva", "ze1@teste.com", "senha1234").getSlug());
        assertEquals("barbearia-do-ze-2", cadastro.cadastrar("Barbearia do Zé!", "Zé Souza", "ze2@teste.com", "senha1234").getSlug());
    }

    @Test
    void recusaEmailRepetidoESenhaCurta() {
        cadastro.cadastrar("Barbearia Um", "Fulano", "dono@teste.com", "senha1234");
        assertThrows(RegraNegocioException.class, () -> cadastro.cadastrar("Barbearia Dois", "Ciclano", "DONO@teste.com", "senha1234"));
        assertThrows(RegraNegocioException.class, () -> cadastro.cadastrar("Barbearia Três", "Beltrano", "b@teste.com", "123"));
    }
}
