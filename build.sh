#!/usr/bin/env bash
# Prepara o site para rodar em produção: instala dependências, junta os arquivos estáticos e atualiza o banco.
set -o errexit
pip install -r requirements.txt
python manage.py collectstatic --no-input
python manage.py migrate --no-input
