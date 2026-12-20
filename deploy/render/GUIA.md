# Colocar no ar no Render (grátis, sem cartão)

Serve para demo e piloto. O site fica no ar 24h com o UptimeRobot, mas o **banco grátis do Render expira em 30 dias**
e não tem backup: antes disso, mude para um banco que dura (veja o fim deste guia).
Neste modo o endereço das barbearias é `SEUSITE.onrender.com/b/nome-da-barbearia/` (sem subdomínio por barbearia).

## 1. Criar o site
1. Entre em https://render.com com o GitHub.
2. **New → Blueprint** e escolha o repositório `barbermanager-web`.
3. O Render pede 4 valores (ficam só no painel do Render, não vão para o GitHub):
   - `GESTAO_EMAIL`: o e-mail do **seu** acesso de gestão (não pode ser o de nenhuma barbearia).
   - `GESTAO_SENHA`: a senha da gestão (mínimo 8 caracteres).
   - `DEMO_EMAIL`: o e-mail de login da barbearia de demonstração, por exemplo `demo@barbermanager.com`.
   - `DEMO_SENHA`: a senha da demo.
4. Clique em **Apply** e espere o primeiro deploy (uns 5 minutos). No fim aparece `Live` e o endereço `https://barbermanager-xxxx.onrender.com`.

## 2. Conferir
- `https://SEUSITE.onrender.com/saude/` deve mostrar `ok`.
- `https://SEUSITE.onrender.com/entrar/` com o e-mail e a senha da **demo**: abre o painel com agenda cheia.
- A página dos clientes da demo: `https://SEUSITE.onrender.com/b/barbearia-do-ze/`.
- Com o e-mail e a senha da **gestão**: abre `/gestao/` com todas as barbearias.

## 3. Não deixar o site dormir (UptimeRobot)
O Render grátis dorme depois de 15 minutos sem visita. O UptimeRobot visita o site a cada 5 minutos e também te avisa se ele cair.
1. Crie a conta grátis em https://uptimerobot.com.
2. **New monitor**, tipo **HTTP(s)**, nome `BarberManager`, URL `https://SEUSITE.onrender.com/saude/`, intervalo de 5 minutos.
3. Em alerta, deixe o seu e-mail.

## 4. Atualizar
Todo `git push` na `main` faz o Render publicar de novo sozinho. A demo não é apagada (só é criada se ainda não existir).
Para recriar a demo com datas novas antes de uma apresentação: no painel do Render, em **Environment**, troque o `DEMO_EMAIL`
por outro e-mail e faça **Manual Deploy**.

## 5. Opcionais
No painel do Render, em **Environment**, dá para acrescentar: `CONTATO_EMAIL` (aparece nos termos),
`MP_ACCESS_TOKEN` e `MP_WEBHOOK_SECRET` (cobrança), `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`
(e-mails de senha e de agendamento) e `ADMIN_EMAIL` (aviso de erros). Detalhes em `deploy/oracle/GUIA.md`.

## Antes dos 30 dias do banco
Quando o barbeiro começar a usar de verdade, troque para um banco que dura: o Render pago (a partir de uns US$ 7 por mês)
ou um PostgreSQL externo. Em qualquer caso, o endereço novo vai na variável `DATABASE_URL` e o sistema cria as tabelas sozinho.
Peça ajuda aqui que a gente move os dados.
