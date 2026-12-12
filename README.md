# BarberManager Web

Agenda online para barbearias. Cada barbearia cria sua conta, cadastra barbeiros e serviços e ganha um
**link de agendamento** para mandar aos clientes, que marcam horário pelo celular, sem instalar nada.

Feito em **Python com Django**, banco **PostgreSQL** em produção e **SQLite** para testar no computador.

## O que tem

| Para o barbeiro (painel, com login) | Para o cliente (link público `/b/nome-da-barbearia/`) |
| --- | --- |
| Agenda do dia com concluir, cancelar e WhatsApp do cliente | Escolhe serviço, barbeiro, dia e horário |
| Clientes com histórico e total gasto | Só aparecem horários livres de verdade |
| Barbeiros (ativar e inativar) e serviços (preço e duração) | Informa nome e WhatsApp e pronto |
| Relatório de faturamento por período, barbeiro e serviço | Página de confirmação |
| Horário de funcionamento e link para divulgar | |

Tema claro e escuro (segue o do aparelho e pode ser trocado no botão de sol/lua). Cada barbearia só enxerga os próprios dados.

## Regras de negócio

- Só agenda em dia e horário de funcionamento (segunda a sábado; domingo se a barbearia marcar), com o serviço inteiro cabendo no expediente, e nunca no passado.
- O barbeiro não pode ter dois atendimentos ao mesmo tempo. A gravação trava o barbeiro no banco, então dois clientes marcando ao mesmo tempo não pegam o mesmo horário.
- O preço fica registrado no agendamento: reajustar um serviço não muda o faturamento passado.
- Atendimento concluído não pode ser excluído; barbeiro ou serviço com histórico é inativado em vez de apagado.
- Pelo link público, cada telefone pode ter até 3 horários futuros e marcar com até 30 dias de antecedência.

## Rodar no computador

Precisa do Python 3.12 ou mais novo.

```bash
python -m venv .venv
source .venv/bin/activate          # no Windows: .venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

Abra http://localhost:8000, crie uma conta e pronto.

Testes:

```bash
python manage.py test
```

## Colocar no ar

**Recomendado (grátis e sem prazo):** Oracle Cloud + DuckDNS. Passo a passo em [`deploy/oracle/GUIA.md`](deploy/oracle/GUIA.md).

**Alternativa:** Tudo no **Render** (render.com): o site e o banco PostgreSQL.

1. Crie uma conta no Render entrando com o GitHub.
2. Clique em **New → Blueprint** e escolha este repositório. O Render lê o `render.yaml`,
   cria o site e o banco e liga um no outro sozinho.
3. Espere o primeiro deploy (alguns minutos). O site fica em `https://barbermanager-xxxx.onrender.com`.

Cuidados com o plano grátis:
- O site "dorme" depois de 15 minutos sem visitas, e a primeira visita seguinte demora cerca de um minuto.
- O banco grátis do Render tem prazo de validade (veja o prazo atual no painel do Render). Antes de vencer,
  mude o banco para um plano pago, senão os dados são apagados.

Em qualquer outro servidor, rode `./build.sh` e depois `gunicorn config.wsgi:application`, com estas variáveis:

| Variável | Exemplo |
| --- | --- |
| `DATABASE_URL` | `postgresql://usuario:senha@host:5432/barbermanager` |
| `SECRET_KEY` | um texto longo e aleatório |
| `DEBUG` | `0` |
| `ALLOWED_HOSTS` | `barbermanager.duckdns.org` |

## Organização do código

```text
config/                 configurações do Django
agenda/
├── models.py           tabelas (Barbearia, Cliente, Barbeiro, Servico, Agendamento)
├── servicos.py         regras de negócio
├── validacao.py        validações de nome, telefone, e-mail e preço
├── views_conta.py      início, cadastro, login
├── views_painel.py     telas do painel
├── views_publico.py    página de agendamento do cliente
├── templates/          telas
├── static/css/app.css  visual e temas
└── tests/              testes automatizados
```
