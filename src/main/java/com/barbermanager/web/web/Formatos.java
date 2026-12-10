package com.barbermanager.web.web;

import com.barbermanager.web.servico.Validacao;
import org.springframework.stereotype.Component;

import java.math.BigDecimal;
import java.text.NumberFormat;
import java.time.LocalDate;
import java.time.LocalDateTime;
import java.time.LocalTime;
import java.time.format.DateTimeFormatter;
import java.time.format.TextStyle;
import java.util.Locale;

/** Formatação em português usada nas telas: ${@fmt.moeda(valor)}. */
@Component("fmt")
public class Formatos {

    private static final Locale BR = Locale.of("pt", "BR");
    private static final DateTimeFormatter DATA = DateTimeFormatter.ofPattern("dd/MM/yyyy");
    private static final DateTimeFormatter HORA = DateTimeFormatter.ofPattern("HH:mm");

    public String moeda(BigDecimal valor) {
        return valor == null ? "" : NumberFormat.getCurrencyInstance(BR).format(valor);
    }

    /** Valor para campo de formulário: 35,50. */
    public String decimal(BigDecimal valor) {
        return valor == null ? "" : valor.toPlainString().replace('.', ',');
    }

    public String telefone(String digitos) {
        return Validacao.formatarTelefone(digitos);
    }

    public String data(LocalDate d) {
        return d == null ? "" : d.format(DATA);
    }

    public String data(LocalDateTime d) {
        return d == null ? "" : d.format(DATA);
    }

    public String hora(LocalTime t) {
        return t == null ? "" : t.format(HORA);
    }

    public String hora(LocalDateTime d) {
        return d == null ? "" : d.format(HORA);
    }

    /** "terça, 15/12". */
    public String diaCurto(LocalDate d) {
        if (d == null) return "";
        String semana = d.getDayOfWeek().getDisplayName(TextStyle.FULL, BR).replace("-feira", "");
        return semana + ", " + d.format(DateTimeFormatter.ofPattern("dd/MM"));
    }

    /** Link para WhatsApp com o número no formato internacional. */
    public String whatsapp(String digitos) {
        return digitos == null ? "" : "https://wa.me/55" + digitos;
    }
}
