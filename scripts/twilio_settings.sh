#!/bin/sh
# Put the Twilio WhatsApp Sandbox settings (messaging/v1 amendment A2, CHAT-57) into the server's .env and switch the
# WhatsApp provider to Twilio. The auth token is pasted at a hidden prompt and goes over SSH stdin only: never on screen,
# in shell history, in chat or in git. Each value replaces an earlier one of the same name. Then restarts the API.
# Usage: scripts/twilio_settings.sh
set -eu
SERVER="${KN_SERVER:-kisaniti@172.128.33.73}"
KEY="${KN_SSH_KEY:-$HOME/.ssh/kisaniti_azure}"
DOMAIN_URL="${KN_TWILIO_WEBHOOK_URL:-https://app.kisaniti.in/api/v1/webhooks/twilio}"
remote() { ssh -i "$KEY" -o BatchMode=yes "$SERVER" "$@"; }
SET='cd kisaniti && read -r v && [ -n "$v" ] && { grep -v "^$1=" .env > .env.new || true; printf "%s=%s\n" "$1" "$v" >> .env.new; chmod 600 .env.new; mv .env.new .env; echo "$1 saved (length ${#v})"; }'
put() { printf '%s\n' "$2" | remote "sh -c '$SET' _ $1"; }

remote true || { echo "FAIL: cannot reach the server with $KEY"; exit 1; }
printf 'Twilio Account SID (starts with AC, shown on the Twilio console home): '
read -r sid
echo "$sid" | grep -Eq '^AC[0-9a-f]{32}$' || { echo "FAIL: that is not an Account SID (AC + 32 characters)"; exit 1; }
printf 'Twilio Auth Token (console home, click Show, copy; nothing is shown while you paste): '
stty -echo; read -r tok; stty echo; echo
[ -n "$tok" ] || { echo "FAIL: nothing pasted"; exit 1; }
printf 'Sandbox number [whatsapp:+14155238886]: '
read -r from
from="${from:-whatsapp:+14155238886}"
echo "$from" | grep -Eq '^whatsapp:\+[1-9][0-9]{6,14}$' || { echo "FAIL: write it as whatsapp:+<digits>"; exit 1; }

put KN_TWILIO_ACCOUNT_SID "$sid"
put KN_TWILIO_AUTH_TOKEN "$tok"
put KN_TWILIO_FROM "$from"
put KN_TWILIO_WEBHOOK_URL "$DOMAIN_URL"
put KN_WA_PROVIDER twilio
remote 'cd kisaniti && docker compose up -d --wait backend >/dev/null 2>&1 && echo "API restarted with the Twilio settings"'
echo "In the Twilio sandbox settings, set 'When a message comes in' to: $DOMAIN_URL (method POST)"
echo done
