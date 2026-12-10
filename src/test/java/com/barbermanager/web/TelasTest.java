package com.barbermanager.web;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.context.annotation.Import;
import org.springframework.mock.web.MockHttpSession;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.MvcResult;

import static org.hamcrest.Matchers.containsString;
import static org.springframework.security.test.web.servlet.request.SecurityMockMvcRequestPostProcessors.csrf;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

/** Percorre o site de ponta a ponta: cadastro, painel, telas e agendamento pelo link público. */
@SpringBootTest
@AutoConfigureMockMvc
@Import(RelogioFixo.class)
class TelasTest {

    @Autowired MockMvc mvc;

    @Test
    void paginasAbertasEPainelProtegido() throws Exception {
        mvc.perform(get("/")).andExpect(status().isOk()).andExpect(content().string(containsString("Criar minha barbearia")));
        mvc.perform(get("/entrar")).andExpect(status().isOk());
        mvc.perform(get("/cadastro")).andExpect(status().isOk());
        mvc.perform(get("/painel")).andExpect(status().is3xxRedirection()).andExpect(redirectedUrlPattern("**/entrar"));
        mvc.perform(get("/b/nao-existe")).andExpect(status().isNotFound());
    }

    @Test
    void fluxoCompleto() throws Exception {
        MvcResult r = mvc.perform(post("/cadastro").with(csrf())
                        .param("barbearia", "Barbearia Fluxo").param("nome", "Dono Fluxo")
                        .param("email", "fluxo@teste.com").param("senha", "senha1234"))
                .andExpect(redirectedUrl("/painel?bemvindo")).andReturn();
        MockHttpSession sessao = (MockHttpSession) r.getRequest().getSession(false);

        for (String tela : new String[]{"/painel", "/painel?dia=2030-01-08", "/painel/clientes", "/painel/barbeiros",
                "/painel/servicos", "/painel/barbearia", "/painel/relatorio"}) {
            mvc.perform(get(tela).session(sessao)).andExpect(status().isOk());
        }

        // Cliente marca pelo link público
        mvc.perform(get("/b/barbearia-fluxo")).andExpect(status().isOk()).andExpect(content().string(containsString("Corte")));
        String servico = servicoId(sessao);
        String barbeiro = barbeiroId(sessao);
        mvc.perform(get("/b/barbearia-fluxo").param("servico", servico).param("barbeiro", barbeiro).param("dia", "2030-01-08"))
                .andExpect(status().isOk()).andExpect(content().string(containsString(">09:00</a>")));

        mvc.perform(post("/b/barbearia-fluxo").with(csrf())
                        .param("servico", servico).param("barbeiro", barbeiro)
                        .param("dia", "2030-01-08").param("hora", "09:00")
                        .param("nome", "Cliente Online").param("telefone", "(11) 97777-6666"))
                .andExpect(status().isOk()).andExpect(content().string(containsString("Horário marcado")));

        mvc.perform(get("/painel?dia=2030-01-08").session(sessao))
                .andExpect(content().string(containsString("Cliente Online")))
                .andExpect(content().string(containsString("marcou online")));

        // O mesmo horário não aparece mais e não pode ser marcado de novo
        mvc.perform(get("/b/barbearia-fluxo").param("servico", servico).param("barbeiro", barbeiro).param("dia", "2030-01-08"))
                .andExpect(content().string(org.hamcrest.Matchers.not(containsString(">09:00</a>"))));
        mvc.perform(post("/b/barbearia-fluxo").with(csrf())
                        .param("servico", servico).param("barbeiro", barbeiro)
                        .param("dia", "2030-01-08").param("hora", "09:00")
                        .param("nome", "Outra Pessoa").param("telefone", "11966665555"))
                .andExpect(content().string(containsString("já tem um atendimento nesse horário")));
        mvc.perform(get("/painel/clientes").session(sessao)).andExpect(content().string(containsString("Cliente Online")));
    }

    private String servicoId(MockHttpSession sessao) throws Exception {
        return idDaPrimeiraOpcao(sessao, "servicoId");
    }

    private String barbeiroId(MockHttpSession sessao) throws Exception {
        return idDaPrimeiraOpcao(sessao, "barbeiroId");
    }

    private String idDaPrimeiraOpcao(MockHttpSession sessao, String select) throws Exception {
        String html = mvc.perform(get("/painel").session(sessao)).andReturn().getResponse().getContentAsString();
        String depois = html.substring(html.indexOf("name=\"" + select + "\""));
        String v = depois.substring(depois.indexOf("value=\"") + 7);
        return v.substring(0, v.indexOf('"'));
    }
}
