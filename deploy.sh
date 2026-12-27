#!/bin/bash
set -e

# Atualiza o SAFA 3 que já está clonado em /var/www/safapf_3.
# A pasta /var/www/safapf (produção atual) não entra neste script.

APP_DIR="/var/www/safapf_3"
SERVICE="safapf3"
BRANCH="main"

echo "Puxando código do Git..."
cd "$APP_DIR"
sudo git pull origin "$BRANCH"

echo "Ajustando dono dos arquivos..."
sudo chown -R www-data:www-data "$APP_DIR"

echo "Atualizando dependências do backend..."
sudo -u www-data "$APP_DIR/backend/venv/bin/pip" install -r "$APP_DIR/backend/requirements.txt"

echo "Buildando frontend..."
cd "$APP_DIR/frontend"
sudo -u www-data npm ci
sudo -u www-data npm run build

echo "Ajustando dono dos arquivos..."
sudo chown -R www-data:www-data "$APP_DIR"

echo "Reiniciando backend..."
sudo systemctl restart "$SERVICE"

echo "Recarregando Nginx..."
sudo systemctl reload nginx

echo ""
echo "Deploy do SAFA 3 concluído."
echo "Pasta: $APP_DIR"
echo "A produção antiga em /var/www/safapf permanece no lugar."
