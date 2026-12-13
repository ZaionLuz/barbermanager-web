# Colocar o BarberManager no ar (Oracle Cloud grátis + DuckDNS)

Resultado: site em `https://SEUNOME.duckdns.org`, com HTTPS, no ar 24h, de graça.

## 1. DuckDNS (endereço)
1. Entre em https://www.duckdns.org com sua conta Google ou GitHub.
2. Crie um subdomínio, por exemplo `barbermanager`.
3. Guarde o **token** que aparece no topo da página. Ele é uma senha: não mande para ninguém.

## 2. Oracle Cloud (servidor)
1. Crie a conta em https://www.oracle.com/cloud/free/. Pede cartão só para verificar; o plano Always Free não cobra.
2. Vá em **Compute → Instances → Create instance**.
   - Image: **Ubuntu 24.04**.
   - Shape: **VM.Standard.A1.Flex** (ARM, 1 OCPU e 6 GB já sobra) ou **VM.Standard.E2.1.Micro**. Os dois têm o selo "Always Free".
   - Em SSH keys, baixe a chave privada (arquivo `.key`).
3. Depois de criada, anote o **Public IP**.
4. Libere as portas do site: na instância, clique na **Subnet → Security List padrão → Add Ingress Rules**:
   - Source CIDR `0.0.0.0/0`, protocolo TCP, porta de destino `80`.
   - Repita para a porta `443`.

## 3. Mandar o projeto e instalar
No seu PC, dentro da pasta do projeto:

```bash
scp -i caminho/da/chave.key -r . ubuntu@IP_DO_SERVIDOR:~/barbermanager-web
```

```bash
ssh -i caminho/da/chave.key ubuntu@IP_DO_SERVIDOR
```

Já no servidor:

```bash
cd ~/barbermanager-web && sudo bash deploy/oracle/instalar.sh
```

O script pede o subdomínio e o token e faz o resto: banco PostgreSQL, site sempre ligado, HTTPS automático, DuckDNS atualizado a cada 5 minutos e backup diário do banco em `/var/backups/barbermanager`.

No fim, abra `https://SEUNOME.duckdns.org`. O cadeado pode levar 1 minuto na primeira vez.

## 4. Atualizar depois
Mande os arquivos de novo com o mesmo `scp` e rode no servidor:

```bash
cd ~/barbermanager-web && sudo bash deploy/oracle/atualizar.sh
```

Ele faz um backup antes de atualizar.

## Se algo der errado
| Problema | Comando |
|---|---|
| Ver erro do site | `sudo journalctl -u barbermanager -n 50` |
| Ver erro do HTTPS | `sudo journalctl -u caddy -n 50` |
| Reiniciar o site | `sudo systemctl restart barbermanager` |
| Restaurar backup | `sudo -u postgres pg_restore -c -d barbermanager /var/backups/barbermanager/ARQUIVO.dump` |

Se o site não abre de fora mas funciona no servidor, quase sempre é a Security List do passo 2.4.

## Subdomínio de cada barbearia
Cada barbearia cadastrada ganha o próprio endereço, sem configurar nada:
`https://barbearia-do-ze.SEUNOME.duckdns.org`. O DuckDNS já aponta esses subdomínios para o servidor,
e o HTTPS de cada um é criado na primeira visita (a primeira abertura pode demorar uns segundos).
O link certo aparece no painel, em **Barbearia**. O endereço antigo `/b/nome-da-barbearia/` continua funcionando.

Com domínio próprio (ex.: `barbermanager.com.br`), crie no DNS dois registros **A** com o IP do servidor:
um para `@` e outro para `*`. Depois rode no servidor:

```bash
cd ~/barbermanager-web && sudo DOMINIO_PROPRIO=barbermanager.com.br bash deploy/oracle/instalar.sh
```

## Cobrança pelo Mercado Pago
Cada barbearia nova ganha 14 dias grátis. Depois disso o painel pede a assinatura mensal
(a página de agendamento dos clientes continua no ar).

1. Entre em https://www.mercadopago.com.br/developers/panel/app e crie uma aplicação
   (tipo "Pagamentos online", produto "Assinaturas").
2. Em **Credenciais de produção**, copie o **Access Token**.
3. Em **Webhooks**, cadastre a URL `https://SEUNOME.duckdns.org/webhooks/mercadopago/`,
   marque os eventos **Planos e assinaturas** e salve. Copie a **assinatura secreta**.
4. No servidor, coloque as chaves no arquivo de configuração e reinicie o site:

```bash
sudo nano /etc/barbermanager.env
```

Acrescente estas linhas (com os seus valores) e salve:

```
MP_ACCESS_TOKEN=APP_USR-...
MP_WEBHOOK_SECRET=...
PLANO_VALOR=39.90
CONTATO_EMAIL=seu-email-de-contato@gmail.com
```

```bash
sudo systemctl restart barbermanager
```

Para testar sem dinheiro de verdade, use primeiro as **credenciais de teste** e os usuários de teste
do Mercado Pago; depois troque pelas de produção. Nunca mande essas chaves para ninguém nem coloque no GitHub.

## Barbearia de demonstração
Para mostrar o sistema já com agenda cheia, clientes e faturamento, rode no servidor:

```bash
cd /opt/barbermanager && sudo -u barbermanager bash -c 'set -a; . /etc/barbermanager.env; set +a; .venv/bin/python manage.py criar_demo --nome "Barbearia do Zé" --email demo@barbermanager.com --senha demo1234'
```

Ela fica em `https://barbearia-do-ze.SEUNOME.duckdns.org` e o painel abre com o e-mail e a senha acima.
Rodar de novo apaga a demo e cria outra com as datas atualizadas (bom fazer antes de cada apresentação).

## E-mail (recuperar senha)
O link "Esqueci minha senha" manda um e-mail com um link que vale 1 dia. Para o e-mail sair de verdade,
configure um SMTP. O jeito mais fácil e grátis é o **Brevo** (300 e-mails por dia):

1. Crie a conta em https://www.brevo.com e confirme o e-mail remetente.
2. Em **SMTP & API → SMTP**, gere uma chave SMTP.
3. Acrescente no `/etc/barbermanager.env` e reinicie o site (`sudo systemctl restart barbermanager`):

```
EMAIL_HOST=smtp-relay.brevo.com
EMAIL_PORT=587
EMAIL_HOST_USER=seu-login-smtp@smtp-brevo.com
EMAIL_HOST_PASSWORD=chave-smtp
EMAIL_REMETENTE=BarberManager <seu-email-confirmado@gmail.com>
```

Também funciona com o Gmail (`smtp.gmail.com`, porta 587, usando uma "senha de app" do Google).
Sem configurar, o e-mail só aparece no log: `sudo journalctl -u barbermanager -n 50`.

## Seu painel de gestão
Um painel só seu, em `https://SEUNOME.duckdns.org/gestao/`, mostra todas as barbearias: quem está em teste,
quem paga, quem venceu, a receita mensal prevista e o uso de cada uma. Também dá para liberar 30 dias grátis
para uma barbearia (cortesia ou pagamento por fora).

Crie o seu acesso uma vez no servidor, com um e-mail que **não** seja de nenhuma barbearia (o comando pede a senha):

```bash
cd /opt/barbermanager && sudo -u barbermanager bash -c 'set -a; . /etc/barbermanager.env; set +a; .venv/bin/python manage.py criar_admin --email seu-email@gmail.com'
```

Depois é só entrar pela tela de login normal: esse usuário vai direto para a gestão.
Ninguém mais consegue abrir essa página.

## Backup fora do servidor (Object Storage da Oracle, grátis até 20 GB)
Todo dia às 03:30 o servidor faz o backup do banco e guarda 14 dias em `/var/backups/barbermanager`.
Para ter também uma cópia **fora da VM** (se a máquina der problema, os dados continuam salvos):

1. No painel da Oracle, vá em **Storage → Buckets → Create Bucket**, com o nome `barbermanager-backups`.
2. Anote o **Namespace** (aparece na página do bucket) e a **região** (ex.: `sa-saopaulo-1`).
3. Clique no seu usuário (canto de cima) → **Customer Secret Keys → Generate Secret Key**.
   Copie a **chave secreta** na hora (ela só aparece uma vez) e o **Access Key** da lista.
4. No servidor, crie o arquivo de configuração:

```bash
sudo nano /etc/barbermanager-backup.env
```

```
OCI_S3_ENDPOINT=https://NAMESPACE.compat.objectstorage.REGIAO.oraclecloud.com
OCI_S3_REGIAO=REGIAO
OCI_S3_CHAVE=access-key
OCI_S3_SEGREDO=chave-secreta
OCI_BUCKET=barbermanager-backups
```

```bash
sudo chmod 600 /etc/barbermanager-backup.env && sudo barbermanager-backup
```

Se aparecer "Cópia enviada para o bucket", está funcionando. Lá ficam os últimos 60 dias.
Para restaurar um backup baixado do bucket:
`sudo -u postgres pg_restore -c -d barbermanager ARQUIVO.dump` e depois `sudo systemctl restart barbermanager`.

## Saber quando o site cai ou dá erro
- **Site fora do ar:** crie uma conta grátis em https://uptimerobot.com, clique em **New monitor**, tipo **HTTP(s)**,
  endereço `https://SEUNOME.duckdns.org/saude/`, a cada 5 minutos. Ele te avisa por e-mail se o site ou o banco caírem.
- **Erros no site:** com o e-mail configurado, acrescente no `/etc/barbermanager.env` a linha
  `ADMIN_EMAIL=seu-email@gmail.com` e reinicie (`sudo systemctl restart barbermanager`).
  A cada erro você recebe um e-mail com os detalhes.

## Proteções que já vêm ligadas
- Login: depois de 10 senhas erradas seguidas, o mesmo IP espera 15 minutos.
- Cadastro: até 5 contas novas por hora por IP. Recuperar senha: até 5 pedidos por hora por IP.
- Página de agendamento: até 10 tentativas por hora por IP (e cada telefone só pode ter 3 horários futuros).

## Aviso de agendamento novo
Quando um cliente marca pelo link, a barbearia recebe um e-mail com o nome, o horário, o serviço e o WhatsApp do cliente
(precisa do e-mail configurado). Cada barbearia pode desligar isso na tela **Barbearia** do painel.
