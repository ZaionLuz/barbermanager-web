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

O jeito mais simples é usar um serviço que roda o `Dockerfile` deste repositório (Render, Railway, Fly.io)
com um banco PostgreSQL ou MySQL. Configure estas variáveis de ambiente no serviço:

| Variável | Exemplo |
| --- | --- |
| `SPRING_DATASOURCE_URL` | `jdbc:postgresql://host:5432/barbermanager` |
| `SPRING_DATASOURCE_USERNAME` | usuário do banco |
| `SPRING_DATASOURCE_PASSWORD` | senha do banco |
| `APP_CHAVE_LEMBRAR` | um texto longo e aleatório (usado no "continuar conectado") |

A porta vem da variável `PORT`, que esses serviços já definem. As tabelas são criadas sozinhas na primeira vez.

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
