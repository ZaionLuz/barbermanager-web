# BarberManager Web

Agenda online para barbearias. Cada barbearia cria sua conta, cadastra barbeiros e serviços e ganha um
**link de agendamento** para mandar aos clientes, que marcam horário pelo celular, sem instalar nada.

Feito em **Java 21 + Spring Boot**, com telas em **Thymeleaf** e banco **MySQL ou PostgreSQL**
(H2 para testar no computador sem instalar nada).

## O que tem

| Para o barbeiro (painel, com login) | Para o cliente (link público `/b/nome-da-barbearia`) |
| --- | --- |
| Agenda do dia com concluir, cancelar e WhatsApp do cliente | Escolhe serviço, barbeiro, dia e horário |
| Clientes com histórico e total gasto | Só aparecem horários livres de verdade |
| Barbeiros (ativar e inativar) e serviços (preço e duração) | Informa nome e WhatsApp e pronto |
| Relatório de faturamento por período, barbeiro e serviço | Página de confirmação |
| Horário de funcionamento e link para divulgar | |

Cada barbearia só enxerga os próprios dados.

## Regras de negócio

- Só agenda em dia e horário de funcionamento (segunda a sábado; domingo se a barbearia marcar), com o serviço inteiro cabendo no expediente, e nunca no passado.
- O barbeiro não pode ter dois atendimentos ao mesmo tempo. A gravação trava o barbeiro no banco, então dois clientes marcando ao mesmo tempo não pegam o mesmo horário.
- O preço fica registrado no agendamento: reajustar um serviço não muda o faturamento passado.
- Atendimento concluído não pode ser excluído; barbeiro ou serviço com histórico é inativado em vez de apagado.
- Pelo link público, cada telefone pode ter até 3 horários futuros e marcar com até 30 dias de antecedência.

## Rodar no computador

Precisa só do Java 21 e do Maven (ou do IntelliJ).

```bash
mvn spring-boot:run
```

Abra http://localhost:8080, crie uma conta e pronto. Os dados ficam na pasta `data/` (banco H2).
No IntelliJ, é só rodar a classe `BarberManagerApplication`.

Testes:

```bash
mvn test
```

## Colocar no ar

Receita usada: app no **Render** (render.com) e banco PostgreSQL no **Neon** (neon.tech), os dois no plano grátis.

1. **Banco (Neon):** crie uma conta, crie um projeto (região São Paulo, se houver) e copie a
   *connection string*, que começa com `postgresql://`.
2. **App (Render):** crie uma conta entrando com o GitHub, clique em **New → Blueprint** e escolha
   este repositório. O Render lê o `render.yaml` e pede o `DATABASE_URL`: cole o endereço do Neon.
3. Espere o primeiro deploy (alguns minutos). O site fica em `https://barbermanager-xxxx.onrender.com`.

O app aceita o endereço do banco como o provedor entrega (`postgresql://usuario:senha@host/banco`) e cria as
tabelas sozinho. A chave do "continuar conectado" (`APP_CHAVE_LEMBRAR`) é gerada pelo Render.

No plano grátis do Render o site "dorme" depois de 15 minutos sem visitas, e a primeira visita seguinte
demora cerca de um minuto para abrir. Para uso diário numa barbearia, vale o plano pago mais barato.

Outra opção é qualquer serviço que rode o `Dockerfile`, com estas variáveis:

| Variável | Exemplo |
| --- | --- |
| `DATABASE_URL` | `postgresql://usuario:senha@host:5432/barbermanager` |
| `APP_CHAVE_LEMBRAR` | um texto longo e aleatório |

## Organização do código

```text
src/main/java/com/barbermanager/web
├── modelo/        entidades (Barbearia, Usuario, Cliente, Barbeiro, Servico, Agendamento)
├── repositorio/   acesso ao banco (Spring Data JPA)
├── servico/       regras de negócio (AgendaServico, CatalogoServico, CadastroServico, RelatorioServico)
├── seguranca/     login e senhas (Spring Security, BCrypt)
└── web/           controllers das telas
src/main/resources/templates   telas (Thymeleaf)
```
