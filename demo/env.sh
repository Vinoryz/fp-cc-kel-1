# shellcheck shell=bash
# demo/env.sh - set up one terminal for the PaaS/SaaS work (laptop or campus PC).
# Use it with "source", not bash:   source demo/env.sh
# Sets LAB, API, ADDON, VDC_API, VDC_ADDON, VDC_USER, VDC_PASS, T, AUTH, CT,
# and the shell functions paas (the CLI from this checkout) and sensor (hide IPs in evidence).
# Never writes a password anywhere. Run it again in every new window (tokens last 8 hours).

if [ "${BASH_SOURCE[0]}" = "$0" ]; then
  echo "use: source demo/env.sh   (not bash demo/env.sh)"; exit 1
fi

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export REPO

# the lab PC's address: $LAB if set, else from the labpc ssh alias, else ask
if [ -z "${LAB:-}" ]; then
  LAB="$(ssh -G labpc 2>/dev/null | awk '/^hostname /{print $2}')"
  [ "$LAB" = "labpc" ] && LAB=""
fi
[ -n "${LAB:-}" ] || read -rp 'lab PC address: ' LAB
export LAB
export API="http://$LAB:36100" ADDON="http://$LAB:8080/addon/containers"
export VDC_API="$API" VDC_ADDON="$ADDON"
unset VDC_TOKEN   # the CLI would prefer it over VDC_PASS

paas() { PYTHONPATH="$REPO${PYTHONPATH:+:$PYTHONPATH}" python3 -m paas.cli.paas "$@"; }
sensor() { sed -E "s/$LAB/<lab-pc>/g; s/([0-9]{1,3}\.){3}[0-9]{1,3}/<ip>/g"; }
export -f paas sensor 2>/dev/null

if [ "$(curl -s -m 5 -o /dev/null -w '%{http_code}' "$API/docs")" != "200" ]; then
  echo "WARN: $API/docs does not answer 200 (VPN? EDGE_ALLOW? lab PC up?)"
fi

read -rp "account [${VDC_USER:-paas-admin}]: " _u; VDC_USER="${_u:-${VDC_USER:-paas-admin}}"
read -rsp "password $VDC_USER: " VDC_PASS; echo
export VDC_USER VDC_PASS
T="$(curl -s --data-urlencode "username=$VDC_USER" --data-urlencode "password=$VDC_PASS" "$API/auth/token" | jq -r .access_token)"
if [ -z "$T" ] || [ "$T" = "null" ]; then
  echo "FAIL: login as $VDC_USER refused (wrong password?)"; unset T
else
  export T AUTH="Authorization: Bearer $T" CT='Content-Type: application/json'
  echo "OK: logged in as $VDC_USER (token ${T:0:12}...), repo $REPO"
fi
unset _u
