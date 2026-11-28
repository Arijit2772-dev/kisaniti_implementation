#!/bin/sh
# Put the WhatsApp secrets into the server's .env (messaging/v1 A1, docs/WHATSAPP_SETUP.md §4) without them ever
# appearing on screen, in shell history, in chat or in git. The owner pastes the token and the app secret at hidden
# prompts; the verify token is made on the server and copied to this Mac's clipboard for the Meta webhook form.
# Each value replaces an earlier one of the same name. Usage: scripts/wa_secrets.sh
set -eu
SERVER="${KN_SERVER:-kisaniti@172.128.33.73}"
KEY="${KN_SSH_KEY:-$HOME/.ssh/kisaniti_azure}"
remote() { ssh -i "$KEY" -o BatchMode=yes "$SERVER" "$@"; }

# set_value NAME: reads one line on stdin and writes NAME=<line> into ~/kisaniti/.env, replacing any earlier line
SET='cd kisaniti && read -r v && [ -n "$v" ] && { grep -v "^$1=" .env > .env.new || true; printf "%s=%s\n" "$1" "$v" >> .env.new; chmod 600 .env.new; mv .env.new .env; echo "$1 saved (length ${#v})"; }'

ask() {
  printf '%s: ' "$1"
  stty -echo; read -r v; stty echo; echo
  [ -n "$v" ] || { echo "nothing pasted; skipped"; return 1; }
  printf '%s\n' "$v" | remote "sh -c '$SET' _ $2"
}

remote true || { echo "FAIL: cannot reach the server with $KEY"; exit 1; }
echo "Paste each value and press Enter. Nothing is shown while you paste."
ask "WhatsApp access token (Meta: Step 1 Try it out, Generate token)" KN_WA_TOKEN || true
ask "App secret (Meta: App settings, Basic, App secret, Show)" KN_WA_APP_SECRET || true
if remote 'grep -q "^KN_WA_VERIFY_TOKEN=" kisaniti/.env'; then
  echo "KN_WA_VERIFY_TOKEN already set; copying it to the clipboard"
else
  remote 'cd kisaniti && v=$(openssl rand -hex 24) && printf "KN_WA_VERIFY_TOKEN=%s\n" "$v" >> .env && chmod 600 .env' >/dev/null
  echo "KN_WA_VERIFY_TOKEN made on the server"
fi
remote 'grep "^KN_WA_VERIFY_TOKEN=" kisaniti/.env | tail -1 | cut -d= -f2-' | tr -d '\n' | pbcopy
echo "verify token copied to the clipboard (paste it into Meta's webhook form)"
echo "done"
