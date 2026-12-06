#!/usr/bin/env bash
# Staging under the hosting provider's own host name (Hostinger: srv2245616.hstgr.cloud), with a Let's Encrypt
# certificate, while tiptophandyreparatur.de still points to Shopify. Changes no DNS. Run as root after setup.sh:
#
#   sudo LE_EMAIL=tiptophandyreparatur@gmail.com bash deploy/preview-host.sh srv2245616.hstgr.cloud
#
# Same as the staging site: password (user tiptop, /etc/tiptop/staging.htpasswd), noindex.
# Undo: rm /etc/nginx/sites-enabled/tiptop-preview.conf && systemctl reload nginx, and take the host out of
# DJANGO_ALLOWED_HOSTS, DJANGO_CSRF_TRUSTED_ORIGINS and SITE_URL in /etc/tiptop/staging.env.
set -euo pipefail
HOST="${1:?host name, e.g. srv2245616.hstgr.cloud}"
LE_EMAIL="${LE_EMAIL:?set LE_EMAIL}"
ENVFILE=/etc/tiptop/staging.env
SITE=/etc/nginx/sites-available/tiptop-preview.conf
[ "$(id -u)" = 0 ] || { echo "Run as root (sudo)." >&2; exit 1; }
[ -f "$ENVFILE" ] || { echo "Run deploy/setup.sh first." >&2; exit 1; }

http_block() {
  cat <<EOF
server {
    listen 80;
    listen [::]:80;
    server_name ${HOST};
    location /.well-known/acme-challenge/ { root /var/www/letsencrypt; }
    location / { return 301 https://\$host\$request_uri; }
}
EOF
}

echo "==> certificate for ${HOST}"
http_block > "$SITE"
ln -sf "$SITE" /etc/nginx/sites-enabled/tiptop-preview.conf
nginx -t -q && systemctl reload nginx
certbot certonly --webroot -w /var/www/letsencrypt --non-interactive --agree-tos -m "$LE_EMAIL" \
  -d "$HOST" --keep-until-expiring

echo "==> HTTPS site"
{ http_block; cat <<EOF

server {
    listen 443 ssl http2;
    listen [::]:443 ssl http2;
    server_name ${HOST};
    ssl_certificate /etc/letsencrypt/live/${HOST}/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/${HOST}/privkey.pem;
    include snippets/tiptop-ssl.inc;
    auth_basic "TipTop staging";
    auth_basic_user_file /etc/tiptop/staging.htpasswd;
    add_header X-Robots-Tag "noindex, nofollow" always;
    include snippets/tiptop-staging.inc;
}
EOF
} > "$SITE"
nginx -t -q && systemctl reload nginx

echo "==> staging settings"
add_to() {  # add a value to a comma-separated setting unless it is there
  local key=$1 val=$2 cur
  cur="$(sed -n "s|^${key}=||p" "$ENVFILE")"
  case ",${cur}," in *",${val},"*) return ;; esac
  if grep -q "^${key}=" "$ENVFILE"; then sed -i "s|^${key}=.*|${key}=${cur:+${cur},}${val}|" "$ENVFILE"
  else echo "${key}=${val}" >> "$ENVFILE"; fi
}
add_to DJANGO_ALLOWED_HOSTS "$HOST"
add_to DJANGO_CSRF_TRUSTED_ORIGINS "https://${HOST}"
sed -i "s|^SITE_URL=.*|SITE_URL=https://${HOST}|" "$ENVFILE"
systemctl try-restart tiptop-web@staging
grep -E '^(DJANGO_ALLOWED_HOSTS|DJANGO_CSRF_TRUSTED_ORIGINS|SITE_URL)=' "$ENVFILE"
echo "Staging: https://${HOST}/ (user tiptop, password from setup.sh)"
