package com.barbermanager.web;

import java.net.URI;
import java.net.URLDecoder;
import java.nio.charset.StandardCharsets;

/**
 * Provedores como Neon, Render e Railway entregam o banco num endereço só, no formato
 * postgresql://usuario:senha@host:porta/banco?sslmode=require. Esta classe converte esse
 * endereço (vindo da variável DATABASE_URL) para a configuração JDBC que o Spring usa.
 */
final class BancoPorUrl {

    private BancoPorUrl() {
    }

    static void aplicar(String url) {
        if (url == null || url.isBlank()) return;
        String[] jdbc = converter(url.trim());
        if (jdbc == null) return;
        System.setProperty("spring.datasource.url", jdbc[0]);
        if (jdbc[1] != null) System.setProperty("spring.datasource.username", jdbc[1]);
        if (jdbc[2] != null) System.setProperty("spring.datasource.password", jdbc[2]);
    }

    /** Devolve {url JDBC, usuário, senha}, ou null se o endereço não for de PostgreSQL ou MySQL. */
    static String[] converter(String url) {
        if (url.startsWith("jdbc:")) return new String[]{url, null, null};
        URI uri = URI.create(url);
        String tipo = switch (uri.getScheme() == null ? "" : uri.getScheme()) {
            case "postgres", "postgresql" -> "postgresql";
            case "mysql" -> "mysql";
            default -> null;
        };
        if (tipo == null) return null;
        String usuario = null;
        String senha = null;
        if (uri.getRawUserInfo() != null) {
            String[] partes = uri.getRawUserInfo().split(":", 2);
            usuario = URLDecoder.decode(partes[0], StandardCharsets.UTF_8);
            if (partes.length > 1) senha = URLDecoder.decode(partes[1], StandardCharsets.UTF_8);
        }
        String jdbc = "jdbc:" + tipo + "://" + uri.getHost() + (uri.getPort() > 0 ? ":" + uri.getPort() : "")
                + uri.getRawPath() + (uri.getRawQuery() == null ? "" : "?" + uri.getRawQuery());
        return new String[]{jdbc, usuario, senha};
    }
}
