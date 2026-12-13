#!/usr/bin/env bash
# Backup diário do banco: guarda 14 dias no próprio servidor e, se configurado,
# manda uma cópia para o Object Storage da Oracle (guarda 60 dias lá).
# Instalado em /usr/local/bin/barbermanager-backup pelo instalar.sh e rodado pelo cron às 03:30.
# Para rodar na mão: sudo barbermanager-backup
set -euo pipefail

PASTA=/var/backups/barbermanager
CONF=/etc/barbermanager-backup.env
ARQUIVO="$PASTA/barbermanager-$(date +%F).dump"

mkdir -p "$PASTA"
chown postgres:postgres "$PASTA"
chmod 700 "$PASTA"
sudo -u postgres pg_dump -Fc barbermanager | tee "$ARQUIVO.tmp" >/dev/null
mv "$ARQUIVO.tmp" "$ARQUIVO"
find "$PASTA" -name '*.dump' -mtime +14 -delete
echo "Backup local: $ARQUIVO"

[[ -f $CONF ]] || { echo "Cópia fora do servidor não configurada ($CONF)."; exit 0; }
# shellcheck disable=SC1090
source "$CONF"
export RCLONE_CONFIG_OCI_TYPE=s3
export RCLONE_CONFIG_OCI_PROVIDER=Other
export RCLONE_CONFIG_OCI_ENDPOINT="$OCI_S3_ENDPOINT"
export RCLONE_CONFIG_OCI_REGION="$OCI_S3_REGIAO"
export RCLONE_CONFIG_OCI_ACCESS_KEY_ID="$OCI_S3_CHAVE"
export RCLONE_CONFIG_OCI_SECRET_ACCESS_KEY="$OCI_S3_SEGREDO"
export RCLONE_CONFIG_OCI_FORCE_PATH_STYLE=true
rclone copy "$ARQUIVO" "oci:$OCI_BUCKET/" --s3-no-check-bucket
rclone delete "oci:$OCI_BUCKET/" --min-age 60d --include '*.dump'
echo "Cópia enviada para o bucket $OCI_BUCKET."
