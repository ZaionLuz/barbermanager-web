package com.barbermanager.web.servico;

import java.math.BigDecimal;
import java.math.RoundingMode;
import java.util.regex.Pattern;

/** Validações e normalizações de texto usadas pelos serviços. */
public final class Validacao {

    private static final Pattern EMAIL = Pattern.compile("^[\\w.+-]+@[\\w-]+(\\.[\\w-]+)+$");

    private Validacao() {
    }

    public static String texto(String valor, int min, int max, String campo) {
        String t = valor == null ? "" : valor.trim().replaceAll("\\s+", " ");
        if (t.length() < min) {
            throw new RegraNegocioException(campo + (min <= 1 ? " é obrigatório." : " precisa ter pelo menos " + min + " caracteres."));
        }
        if (t.length() > max) {
            throw new RegraNegocioException(campo + " pode ter no máximo " + max + " caracteres.");
        }
        return t;
    }

    public static String opcional(String valor, int max, String campo) {
        if (valor == null || valor.isBlank()) return null;
        return texto(valor, 0, max, campo);
    }

    /** Só dígitos, com DDD: 10 ou 11 números. */
    public static String telefone(String valor) {
        String digitos = valor == null ? "" : valor.replaceAll("\\D", "");
        if (digitos.length() == 13 && digitos.startsWith("55")) digitos = digitos.substring(2);
        if (digitos.length() < 10 || digitos.length() > 11) {
            throw new RegraNegocioException("Informe o telefone com DDD (10 ou 11 números).");
        }
        return digitos;
    }

    public static String email(String valor, boolean obrigatorio) {
        if (valor == null || valor.isBlank()) {
            if (obrigatorio) throw new RegraNegocioException("Informe o e-mail.");
            return null;
        }
        String e = valor.trim().toLowerCase();
        if (e.length() > 120 || !EMAIL.matcher(e).matches()) {
            throw new RegraNegocioException("E-mail inválido.");
        }
        return e;
    }

    /** Aceita 35, 35,50, 35.50 e R$ 1.234,56. */
    public static BigDecimal preco(String valor) {
        if (valor == null || valor.isBlank()) throw new RegraNegocioException("Informe o preço.");
        String t = valor.replace("R$", "").replace(" ", "").trim();
        if (t.contains(",")) t = t.replace(".", "").replace(",", ".");
        BigDecimal preco;
        try {
            preco = new BigDecimal(t);
        } catch (NumberFormatException e) {
            throw new RegraNegocioException("Preço inválido. Use, por exemplo, 35 ou 35,50.");
        }
        if (preco.signum() <= 0) throw new RegraNegocioException("O preço precisa ser maior que zero.");
        return preco.setScale(2, RoundingMode.HALF_UP);
    }

    public static String formatarTelefone(String digitos) {
        if (digitos == null) return "";
        if (digitos.length() == 11) return "(" + digitos.substring(0, 2) + ") " + digitos.substring(2, 7) + "-" + digitos.substring(7);
        if (digitos.length() == 10) return "(" + digitos.substring(0, 2) + ") " + digitos.substring(2, 6) + "-" + digitos.substring(6);
        return digitos;
    }
}
