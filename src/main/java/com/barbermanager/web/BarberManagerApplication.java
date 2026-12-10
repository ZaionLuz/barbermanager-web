package com.barbermanager.web;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.context.annotation.Bean;

import java.time.Clock;
import java.time.ZoneId;

@SpringBootApplication
public class BarberManagerApplication {

    public static final ZoneId FUSO = ZoneId.of("America/Sao_Paulo");

    public static void main(String[] args) {
        BancoPorUrl.aplicar(System.getenv("DATABASE_URL"));
        SpringApplication.run(BarberManagerApplication.class, args);
    }

    /** Relógio no fuso do Brasil: o servidor pode estar em outro fuso. Os testes trocam este bean. */
    @Bean
    Clock relogio() {
        return Clock.system(FUSO);
    }
}
