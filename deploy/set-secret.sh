#!/usr/bin/env bash
# Put one secret (API key, password) into /etc/tiptop/<env>.env without it showing on screen, in the shell history
# or in a chat. Asks for the value, then restarts the site so it takes effect. Run as root on the server:
#
#   sudo bash deploy/set-secret.sh production BREVO_API_KEY
#   sudo bash deploy/set-secret.sh production GOOGLE_PLACES_API_KEY
#
# Spaces are removed from the value (Gmail shows app passwords in groups of four).
set -euo pipefail
ENVNAME="${1:?staging or production}"
KEY="${2:?setting name, e.g. BREVO_API_KEY}"
[[ "$ENVNAME" =~ ^(staging|production)$ ]] || { echo "staging or production" >&2; exit 1; }
[[ "$KEY" =~ ^[A-Z][A-Z0-9_]*$ ]] || { echo "Setting names are upper case, e.g. BREVO_API_KEY" >&2; exit 1; }
[ "$(id -u)" = 0 ] || { echo "Run as root (sudo)." >&2; exit 1; }
F="/etc/tiptop/${ENVNAME}.env"
[ -f "$F" ] || { echo "$F is missing: run deploy/setup.sh first." >&2; exit 1; }

read -rsp "${KEY} for ${ENVNAME} (input hidden): " VAL; echo
VAL="${VAL//[[:space:]]/}"
[ -n "$VAL" ] || { echo "Empty: nothing changed." >&2; exit 1; }
case "$VAL" in *[\"\'\\\$\`]*) echo "Quotes, \$, \` and backslashes aren't supported in this file: nothing changed." >&2; exit 1 ;; esac

tmp="$(mktemp)"
trap 'rm -f "$tmp"' EXIT
grep -v "^${KEY}=" "$F" > "$tmp" || true
printf '%s=%s\n' "$KEY" "$VAL" >> "$tmp"
cat "$tmp" > "$F"   # keeps the file's owner and mode (root:tiptop 640)
echo "${KEY} set for ${ENVNAME}."

if systemctl is-active --quiet "tiptop-web@${ENVNAME}"; then
  systemctl restart "tiptop-web@${ENVNAME}"
  systemctl try-restart "tiptop-worker@${ENVNAME}" "tiptop-beat@${ENVNAME}" 2>/dev/null || true
  echo "Site restarted."
fi
