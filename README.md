# BarberManager

[![Testes](https://github.com/ZaionLuz/barbermanager-web/actions/workflows/testes.yml/badge.svg)](https://github.com/ZaionLuz/barbermanager-web/actions/workflows/testes.yml)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![Django](https://img.shields.io/badge/Django-5.1-092E20?logo=django&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1?logo=postgresql&logoColor=white)

**Agenda online para barbearias, no modelo SaaS.** Cada barbearia cria a conta, cadastra barbeiros e serviços
e ganha um endereço próprio (`nome-da-barbearia.barbermanager...`) onde os clientes marcam horário pelo celular,
sem instalar nada e sem criar conta.

**▶ No ar:** [barbermanager-yk8b.onrender.com](https://barbermanager-yk8b.onrender.com/)

- **Como cliente** (sem conta): [marcar um horário na Barbearia do Zé](https://barbermanager-yk8b.onrender.com/b/barbearia-do-ze/).
- **Como dono da barbearia**: [entrar no painel](https://barbermanager-yk8b.onrender.com/entrar/) com o e-mail `barber@gmail.com` e a senha `barber123`.

O servidor é gratuito e "dorme" sem visitas: o primeiro acesso pode levar cerca de um minuto.

<p align="center">
  <img src="docs/img/agendando.gif" width="300" alt="Cliente marcando um horário pelo celular">
</p>

## Telas

| Agenda do dia | Relatório de faturamento |
| --- | --- |
| ![Agenda do dia no painel](docs/img/agenda.png) | ![Relatório de faturamento no tema escuro](docs/img/relatorio.png) |

![Página da barbearia no celular: escolher serviço, preencher dados e horário confirmado](docs/img/celular.png)

| Página inicial | Assinatura |
| --- | --- |
| ![Página inicial](docs/img/inicio.png) | ![Tela de assinatura](docs/img/assinatura.png) |

## Destaques

- **Multi-barbearia (multi-tenant):** todas usam o mesmo sistema e cada uma só enxerga os próprios dados.
- **Subdomínio por barbearia**, com HTTPS emitido sozinho na primeira visita (Caddy com *on-demand TLS*).
- **Sem horário duplicado:** a gravação trava o barbeiro no banco (`select_for_update`), então dois clientes
  marcando ao mesmo tempo nunca pegam o mesmo horário.
- **Cobrança recorrente pelo Mercado Pago:** 14 dias grátis, assinatura mensal por Pix ou cartão e liberação
  automática pelo webhook, com verificação da assinatura (HMAC) de cada aviso.
- **Recuperação de senha por e-mail**, tema claro e escuro e layout pensado para o celular.
- **Testes automatizados** rodando no GitHub Actions em SQLite e PostgreSQL a cada push.
- **Deploy grátis** na Oracle Cloud com um script só: PostgreSQL, Gunicorn, HTTPS, DuckDNS e backup diário.

## Como funciona

```mermaid
flowchart LR
    C[Cliente no celular] -->|nome-da-barbearia.dominio| K[Caddy HTTPS]
    B[Barbeiro no painel] -->|dominio/painel| K
    K --> G[Gunicorn + Django]
    G --> P[(PostgreSQL)]
    MP[Mercado Pago] -->|webhook| G
    G -->|cria assinatura| MP
```

## O que tem

| Para o barbeiro (painel, com login) | Para o cliente (página da barbearia) |
| --- | --- |
| Agenda do dia com concluir, cancelar e WhatsApp do cliente | Escolhe serviço, barbeiro, dia e horário |
| Clientes com histórico e total gasto | Só aparecem horários livres de verdade |
| Barbeiros (ativar e inativar) e serviços (preço e duração) | Informa nome e WhatsApp e pronto |
| Relatório de faturamento por período, barbeiro e serviço | Página de confirmação |
| Horário de funcionamento, link para divulgar e assinatura | |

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

Abra http://localhost:8000, crie uma conta e pronto. Para ver o sistema já cheio de dados:

```bash
python manage.py criar_demo --nome "Barbearia do Zé"
```

Entre com `demo@barbermanager.com` e a senha `demo1234`.

Testes:

```bash
python manage.py test
```

## Colocar no ar

**Recomendado (grátis e sem prazo):** Oracle Cloud + DuckDNS. Passo a passo em [`deploy/oracle/GUIA.md`](deploy/oracle/GUIA.md).

**Sem cartão (demo e piloto):** Render grátis, passo a passo em [`deploy/render/GUIA.md`](deploy/render/GUIA.md).

**Outra opção:** Tudo no **Render** (render.com): o site e o banco PostgreSQL.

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
├── subdominio.py       subdomínio por barbearia
├── cobranca.py         assinatura mensal pelo Mercado Pago
├── views_webhook.py    avisos do Mercado Pago
├── views_gestao.py     painel do dono da plataforma (/gestao/)
├── management/         comandos criar_demo e criar_admin
├── templates/          telas
├── static/css/app.css  visual e temas
└── tests/              testes automatizados
deploy/oracle/          instalação no servidor (script e guia)
```
