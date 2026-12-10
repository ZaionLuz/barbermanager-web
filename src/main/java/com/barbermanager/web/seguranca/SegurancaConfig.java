package com.barbermanager.web.seguranca;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.security.config.annotation.web.builders.HttpSecurity;
import org.springframework.security.crypto.bcrypt.BCryptPasswordEncoder;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.security.web.SecurityFilterChain;

@Configuration
public class SegurancaConfig {

    @Bean
    SecurityFilterChain filtros(HttpSecurity http,
                               @Value("${app.chave-lembrar}") String chaveLembrar) throws Exception {
        http
            .authorizeHttpRequests(auth -> auth
                .requestMatchers("/", "/cadastro", "/entrar", "/b/**", "/css/**", "/error").permitAll()
                .anyRequest().authenticated())
            .formLogin(form -> form
                .loginPage("/entrar")
                .usernameParameter("email")
                .passwordParameter("senha")
                .defaultSuccessUrl("/painel", true)
                .failureUrl("/entrar?erro")
                .permitAll())
            .logout(sair -> sair.logoutUrl("/sair").logoutSuccessUrl("/?saiu"))
            .rememberMe(lembrar -> lembrar.key(chaveLembrar).rememberMeParameter("lembrar")
                .tokenValiditySeconds(30 * 24 * 3600));
        return http.build();
    }

    @Bean
    PasswordEncoder codificadorDeSenha() {
        return new BCryptPasswordEncoder();
    }
}
