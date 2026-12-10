package com.barbermanager.web;

import org.springframework.boot.test.context.TestConfiguration;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Primary;

import java.time.Clock;
import java.time.LocalDateTime;

/** Nos testes, "agora" é sempre segunda-feira, 07/01/2030, às 10:00. */
@TestConfiguration
public class RelogioFixo {

    public static final LocalDateTime AGORA = LocalDateTime.of(2030, 1, 7, 10, 0);

    @Bean
    @Primary
    Clock relogioFixo() {
        return Clock.fixed(AGORA.atZone(BarberManagerApplication.FUSO).toInstant(), BarberManagerApplication.FUSO);
    }
}
