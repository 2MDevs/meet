#!/usr/bin/env bash
# Instala o site com atualização automática pelo GitHub.
# Uso:  sudo bash instalar.sh meet.seudominio.com.br seu@email.com
set -euo pipefail
DOMINIO="${1:?Informe o subdomínio. Ex.: sudo bash instalar.sh meet.seudominio.com.br seu@email.com}"
EMAIL="${2:?Informe um e-mail para o certificado HTTPS (avisos de vencimento)}"
REPO="https://github.com/2MDevs/meet.git"
APP_DIR=/opt/meet

echo "==> 1/6 Programas (só instala o que faltar)"
FALTA=""
for p in git nginx python3 certbot; do command -v $p >/dev/null || FALTA="$FALTA $p"; done
[ -n "$FALTA" ] && { apt-get update -qq; apt-get install -y -qq git nginx python3 certbot python3-certbot-nginx; }
dpkg -s python3-certbot-nginx >/dev/null 2>&1 || apt-get install -y -qq python3-certbot-nginx

echo "==> 2/6 Código em $APP_DIR"
if [ -d "$APP_DIR/.git" ]; then git -C "$APP_DIR" fetch -q --depth=20 origin main && git -C "$APP_DIR" reset -q --hard origin/main
else git clone -q --depth 20 --branch main "$REPO" "$APP_DIR"; fi
chmod +x "$APP_DIR/deploy/atualizar.sh"

echo "==> 3/6 Atualização automática (a cada 1 minuto)"
cp "$APP_DIR/deploy/meet-update.service" "$APP_DIR/deploy/meet-update.timer" "$APP_DIR/deploy/meet-api.service" /etc/systemd/system/
systemctl daemon-reload
"$APP_DIR/deploy/atualizar.sh" manual >/dev/null
systemctl enable --now meet-update.timer meet-api.service

bash "$APP_DIR/deploy/instalar-voz.sh" || echo "As vozes da AURA não instalaram agora; o atualizar.sh tenta de novo."

echo "==> 4/6 Site no nginx ($DOMINIO)"
CONF=/etc/nginx/sites-available/meet
sed "s/DOMINIO/$DOMINIO/g" "$APP_DIR/deploy/nginx-meet.conf" > "$CONF"
ln -sf "$CONF" /etc/nginx/sites-enabled/meet
nginx -t && systemctl reload nginx

echo "==> 5/6 HTTPS (Let's Encrypt)"
certbot --nginx -d "$DOMINIO" -m "$EMAIL" --agree-tos --non-interactive --redirect

echo "==> 6/6 Conferindo"
sleep 2
curl -fsS "https://$DOMINIO/api/versao" | head -c 300; echo
echo
echo "Pronto: https://$DOMINIO"
echo "Teste da transcrição: https://$DOMINIO/teste-transcricao.html"
echo "Ver as atualizações: journalctl -u meet-update.service -n 20"
