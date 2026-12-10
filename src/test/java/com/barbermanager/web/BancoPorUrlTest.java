package com.barbermanager.web;

import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.*;

class BancoPorUrlTest {

    @Test
    void converteEnderecoDoNeon() {
        String[] r = BancoPorUrl.converter("postgresql://dono:s%40nha@ep-abc.sa-east-1.aws.neon.tech/barbermanager?sslmode=require");
        assertArrayEquals(new String[]{"jdbc:postgresql://ep-abc.sa-east-1.aws.neon.tech/barbermanager?sslmode=require", "dono", "s@nha"}, r);
    }

    @Test
    void converteComPortaEMantemJdbc() {
        assertEquals("jdbc:postgresql://host:5432/db", BancoPorUrl.converter("postgres://u:p@host:5432/db")[0]);
        assertEquals("jdbc:mysql://host:3306/db", BancoPorUrl.converter("mysql://u:p@host:3306/db")[0]);
        assertEquals("jdbc:postgresql://x/y", BancoPorUrl.converter("jdbc:postgresql://x/y")[0]);
        assertNull(BancoPorUrl.converter("http://qualquer"));
    }
}
