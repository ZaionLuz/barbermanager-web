#!/usr/bin/env bash
# Atualiza o site depois de copiar a versão nova do projeto para o servidor.
# Uso, dentro da pasta nova do projeto:  sudo bash deploy/oracle/atualizar.sh
set -euo pipefail
[[ $EUID -eq 0 ]] || { echo "Rode com sudo." >&2; exit 1; }

ORIGEM="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
APP=/opt/barbermanager
ENV_APP=/etc/barbermanager.env
[[ -f $ENV_APP ]] || { echo "Instale primeiro com deploy/oracle/instalar.sh" >&2; exit 1; }

echo "==> Fazendo backup do banco antes de atualizar"
mkdir -p /var/backups/barbermanager
sudo -u postgres pg_dump -Fc barbermanager | tee "/var/backups/barbermanager/antes-de-atualizar-$(date +%F-%H%M).dump" >/dev/null

echo "==> Copiando os arquivos novos"
if [[ "$ORIGEM" != "$APP" ]]; then
    tar -C "$ORIGEM" --exclude=.git --exclude=.venv --exclude=venv --exclude=__pycache__ \
        --exclude=db.sqlite3 --exclude=staticfiles -cf - . | tar -C "$APP" -xf -
fi

echo "==> Atualizando dependências, arquivos e banco"
"$APP/.venv/bin/pip" install -q -r "$APP/requirements.txt"
chown -R barbermanager:barbermanager "$APP"
sudo -u barbermanager bash -c "set -a; . $ENV_APP; set +a; cd $APP; .venv/bin/python manage.py collectstatic --no-input -v0 && .venv/bin/python manage.py migrate --no-input -v0"

command -v rclone >/dev/null || apt-get install -y -qq rclone >/dev/null
install -m 755 "$APP/deploy/oracle/backup.sh" /usr/local/bin/barbermanager-backup
systemctl restart barbermanager
echo "Atualizado."
