#!/usr/bin/env bash
# Prepara o site para rodar em produção: instala dependências, junta os arquivos estáticos e atualiza o banco.
set -o errexit
pip install -r requirements.txt
python manage.py collectstatic --no-input
python manage.py migrate --no-input

# Sem terminal no Render grátis: o acesso de gestão e a demo são criados a partir de variáveis de ambiente.
if [[ -n "${GESTAO_EMAIL:-}" && -n "${GESTAO_SENHA:-}" ]]; then
    python manage.py criar_admin --email "$GESTAO_EMAIL" --senha "$GESTAO_SENHA"
fi
if [[ -n "${DEMO_EMAIL:-}" ]]; then
    python manage.py criar_demo --nome "${DEMO_NOME:-Barbearia Demonstração}" --email "$DEMO_EMAIL" \
        --senha "${DEMO_SENHA:-demo1234}" --se-nao-existir
fi
