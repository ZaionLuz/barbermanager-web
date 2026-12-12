#!/usr/bin/env bash
# Instala o BarberManager num servidor Ubuntu (Oracle Cloud Always Free) com:
#   PostgreSQL, Gunicorn (systemd), Caddy (HTTPS automático), DuckDNS e backup diário do banco.
#
# Uso, dentro da pasta do projeto copiada para o servidor:
#   sudo bash deploy/oracle/instalar.sh
# O script pergunta o subdomínio e o token do DuckDNS. Pode rodar de novo sem perder dados.
set -euo pipefail

if [[ $EUID -ne 0 ]]; then
    echo "Rode com sudo: sudo bash deploy/oracle/instalar.sh" >&2
    exit 1
fi

ORIGEM="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
APP=/opt/barbermanager
USUARIO=barbermanager
ENV_APP=/etc/barbermanager.env
ENV_DUCK=/etc/duckdns.env

passo() { echo -e "\n\033[1;35m==> $*\033[0m"; }

# ------------------------------------------------------------------ DuckDNS
if [[ -f $ENV_DUCK ]]; then
    # shellcheck disable=SC1090
    source "$ENV_DUCK"
fi
if [[ -z "${DUCK_SUB:-}" || -z "${DUCK_TOKEN:-}" ]]; then
    read -rp "Subdomínio do DuckDNS (só a primeira parte, ex.: barbermanager): " DUCK_SUB
    read -rp "Token do DuckDNS (aparece no topo de duckdns.org depois de entrar): " DUCK_TOKEN
fi
DUCK_SUB="${DUCK_SUB%%.duckdns.org}"
DOMINIO="${DOMINIO_PROPRIO:-$DUCK_SUB.duckdns.org}"  # domínio próprio: sudo DOMINIO_PROPRIO=meusite.com.br bash ...

passo "Atualizando o DuckDNS para o IP deste servidor"
RESPOSTA="$(curl -fsS "https://www.duckdns.org/update?domains=${DUCK_SUB}&token=${DUCK_TOKEN}&ip=")" || RESPOSTA="erro"
if [[ "$RESPOSTA" != "OK" ]]; then
    echo "O DuckDNS recusou (resposta: $RESPOSTA). Confira o subdomínio e o token e rode de novo." >&2
    exit 1
fi
umask 077
printf 'DUCK_SUB=%q\nDUCK_TOKEN=%q\n' "$DUCK_SUB" "$DUCK_TOKEN" > "$ENV_DUCK"
umask 022
cat > /etc/cron.d/duckdns <<CRON
# Mantém $DOMINIO apontando para este servidor
*/5 * * * * root . $ENV_DUCK && curl -fsS "https://www.duckdns.org/update?domains=\$DUCK_SUB&token=\$DUCK_TOKEN&ip=" -o /dev/null
CRON
chmod 644 /etc/cron.d/duckdns

# ------------------------------------------------------------------ Pacotes
passo "Instalando Python, PostgreSQL e Caddy"
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y -qq python3 python3-venv python3-pip postgresql curl iptables-persistent debian-keyring debian-archive-keyring apt-transport-https gnupg >/dev/null
if ! command -v caddy >/dev/null; then
    curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/gpg.key' | gpg --dearmor --yes -o /usr/share/keyrings/caddy-stable-archive-keyring.gpg
    curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/debian.deb.txt' > /etc/apt/sources.list.d/caddy-stable.list
    apt-get update -qq
    apt-get install -y -qq caddy >/dev/null
fi

# ------------------------------------------------------------------ Firewall do Ubuntu da Oracle
# As imagens Ubuntu da Oracle bloqueiam tudo menos SSH no iptables. Libera HTTP e HTTPS.
passo "Liberando as portas 80 e 443 no firewall do servidor"
for PORTA in 80 443; do
    if ! iptables -C INPUT -p tcp --dport "$PORTA" -m state --state NEW -j ACCEPT 2>/dev/null; then
        iptables -I INPUT 6 -p tcp --dport "$PORTA" -m state --state NEW -j ACCEPT 2>/dev/null \
            || iptables -I INPUT -p tcp --dport "$PORTA" -m state --state NEW -j ACCEPT
    fi
done
netfilter-persistent save >/dev/null

# ------------------------------------------------------------------ Código
passo "Copiando o projeto para $APP"
id -u "$USUARIO" >/dev/null 2>&1 || useradd --system --home "$APP" --shell /usr/sbin/nologin "$USUARIO"
mkdir -p "$APP"
if [[ "$ORIGEM" != "$APP" ]]; then
    rsync_like() { tar -C "$ORIGEM" --exclude=.git --exclude=.venv --exclude=venv --exclude=__pycache__ \
        --exclude=db.sqlite3 --exclude=staticfiles -cf - . | tar -C "$APP" -xf -; }
    rsync_like
fi

# ------------------------------------------------------------------ Banco
passo "Preparando o banco PostgreSQL"
systemctl enable --now postgresql >/dev/null
if [[ ! -f $ENV_APP ]]; then
    SENHA_DB="$(tr -dc 'A-Za-z0-9' </dev/urandom | head -c 32)"
    SECRET="$(tr -dc 'A-Za-z0-9' </dev/urandom | head -c 60)"
    sudo -u postgres psql -qtc "SELECT 1 FROM pg_roles WHERE rolname='barbermanager'" | grep -q 1 \
        || sudo -u postgres psql -qc "CREATE USER barbermanager WITH PASSWORD '$SENHA_DB';"
    sudo -u postgres psql -qc "ALTER USER barbermanager WITH PASSWORD '$SENHA_DB';"
    sudo -u postgres psql -qtc "SELECT 1 FROM pg_database WHERE datname='barbermanager'" | grep -q 1 \
        || sudo -u postgres psql -qc "CREATE DATABASE barbermanager OWNER barbermanager;"
    umask 077
    cat > "$ENV_APP" <<CONF
DATABASE_URL=postgresql://barbermanager:$SENHA_DB@localhost:5432/barbermanager
SECRET_KEY=$SECRET
DEBUG=0
ALLOWED_HOSTS=$DOMINIO
SITE_DOMINIO=$DOMINIO
CONF
    umask 022
else
    sed -i "s|^ALLOWED_HOSTS=.*|ALLOWED_HOSTS=$DOMINIO|" "$ENV_APP"
    sed -i "/^SITE_DOMINIO=/d" "$ENV_APP"
    echo "SITE_DOMINIO=$DOMINIO" >> "$ENV_APP"
fi
chown root:"$USUARIO" "$ENV_APP"
chmod 640 "$ENV_APP"

# ------------------------------------------------------------------ Python
passo "Instalando as dependências do site"
[[ -d $APP/.venv ]] || python3 -m venv "$APP/.venv"
"$APP/.venv/bin/pip" install -q --upgrade pip
"$APP/.venv/bin/pip" install -q -r "$APP/requirements.txt"
chown -R "$USUARIO":"$USUARIO" "$APP"
roda() { sudo -u "$USUARIO" bash -c "set -a; . $ENV_APP; set +a; cd $APP; .venv/bin/python manage.py $*"; }
roda collectstatic --no-input -v0
roda migrate --no-input -v0

# ------------------------------------------------------------------ Serviço do site
passo "Criando o serviço que mantém o site no ar"
cat > /etc/systemd/system/barbermanager.service <<UNIT
[Unit]
Description=BarberManager (Django + Gunicorn)
After=network.target postgresql.service
Requires=postgresql.service

[Service]
User=$USUARIO
Group=$USUARIO
WorkingDirectory=$APP
EnvironmentFile=$ENV_APP
ExecStart=$APP/.venv/bin/gunicorn config.wsgi:application --bind 127.0.0.1:8000 --workers 2 --timeout 60
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
UNIT
systemctl daemon-reload
systemctl enable barbermanager >/dev/null
systemctl restart barbermanager

# ------------------------------------------------------------------ HTTPS
passo "Configurando o HTTPS para $DOMINIO"
# Cada barbearia tem o seu subdomínio (barbearia-do-ze.$DOMINIO). O certificado de cada um
# é emitido na primeira visita, só se o site confirmar em /tls-ok/ que a barbearia existe.
cat > /etc/caddy/Caddyfile <<CADDY
{
    on_demand_tls {
        ask http://127.0.0.1:8000/tls-ok/
    }
}

$DOMINIO {
    encode gzip
    reverse_proxy 127.0.0.1:8000
}

*.$DOMINIO {
    tls {
        on_demand
    }
    encode gzip
    reverse_proxy 127.0.0.1:8000
}
CADDY
systemctl enable caddy >/dev/null
systemctl reload caddy 2>/dev/null || systemctl restart caddy

# ------------------------------------------------------------------ Backup diário
passo "Agendando backup diário do banco (guarda os últimos 14 dias)"
mkdir -p /var/backups/barbermanager
chown postgres:postgres /var/backups/barbermanager
chmod 700 /var/backups/barbermanager
cat > /etc/cron.d/barbermanager-backup <<'CRON'
# Backup do banco todo dia às 03:30, guardando 14 dias
30 3 * * * postgres pg_dump -Fc barbermanager > /var/backups/barbermanager/barbermanager-$(date +\%F).dump && find /var/backups/barbermanager -name '*.dump' -mtime +14 -delete
CRON
chmod 644 /etc/cron.d/barbermanager-backup

# ------------------------------------------------------------------ Conferência
passo "Conferindo"
sleep 3
if curl -fsS -o /dev/null http://127.0.0.1:8000/ -H "Host: $DOMINIO"; then
    echo "Site respondendo no servidor."
else
    echo "O site não respondeu. Veja o motivo com: sudo journalctl -u barbermanager -n 50" >&2
fi
echo
echo -e "\033[1;36mPronto! Abra https://$DOMINIO\033[0m"
echo "Cada barbearia cadastrada fica em https://NOME-DA-BARBEARIA.$DOMINIO"
echo "Se o cadeado não aparecer, confira se as portas 80 e 443 estão liberadas na Security List da Oracle (veja o guia)."
