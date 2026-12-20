#!/usr/bin/env bash
# demo/preflight.sh - is the cloud ready to record? Run from the campus PC (or a laptop).
#   source demo/env.sh            # once per terminal, as paas-admin
#   demo/preflight.sh             # quick checks
#   demo/preflight.sh --isolasi   # also run saas/cek_isolasi.py (signs up 2 test customers)
# Exit code 0 = no FAIL. WARN lines are worth a look but don't block recording.
set -uo pipefail
REPO="$(cd "$(dirname "$0")/.." && pwd)"
: "${LAB:?run: source demo/env.sh}" "${API:?}" "${ADDON:?}" "${AUTH:?login failed in env.sh}"
paas() { PYTHONPATH="$REPO${PYTHONPATH:+:$PYTHONPATH}" python3 -m paas.cli.paas "$@"; }

fails=0; warns=0
ok()   { printf '  \033[32mOK  \033[0m %s\n' "$*"; }
warn() { printf '  \033[33mWARN\033[0m %s\n' "$*"; warns=$((warns+1)); }
fail() { printf '  \033[31mFAIL\033[0m %s\n' "$*"; fails=$((fails+1)); }
code() { curl -s -m "${2:-5}" -o /dev/null -w '%{http_code}' "$1"; }

echo "== reachability"
[ "$(code "$API/docs")" = 200 ] && ok "cloud API /docs 200" || fail "cloud API /docs not 200"
[ "$(code "http://$LAB:8080/")" = 200 ] && ok "portal 200" || fail "portal not 200"

echo "== SaaS"
line="$(paas list 2>/dev/null | awk '$1=="saas"')"
if [ -z "$line" ]; then
  fail "paas list has no app 'saas' (wrong checkout? run from the repo where it is known)"
else
  reps="$(awk '{print $3}' <<<"$line")"; port="$(awk '{print $4}' <<<"$line")"; rt="$(awk '{print $5}' <<<"$line")"
  [ "${reps:-0}" -ge 2 ] 2>/dev/null && ok "saas: $reps replicas" || fail "saas: $reps replicas (want >= 2)"
  [ "$rt" = running ] && ok "saas router running, port $port" || fail "saas router: $rt (paas heal saas)"
  [ "$(code "http://$LAB:${port:-47100}/ready")" = 200 ] && ok "/ready 200 (env + database)" || fail "/ready not 200 on port $port"
fi
hosts="$(curl -s "$ADDON" -H "$AUTH" | jq -r '.[] | select(.name|test("^saas-[0-9]+$")) | .host' 2>/dev/null | sort -u | wc -l)"
[ "$hosts" -ge 2 ] && ok "saas replicas on $hosts different container hosts" || warn "saas replicas on $hosts container host(s)"

echo "== leftovers"
others="$(paas list 2>/dev/null | awk 'NR>1 && $1!="saas"{print $1"("$3" replicas)"}' | xargs)"
[ -z "$others" ] && ok "no other apps in tenant paas" || warn "other apps in paas: $others (delete test apps before recording)"
stuck="$(curl -s "$ADDON/jobs" -H "$AUTH" | jq '[.[] | select(.state=="started")] | length' 2>/dev/null)"
[ "${stuck:-0}" = 0 ] && ok "no container jobs still running" || warn "$stuck container job(s) still 'started' (stuck image pull? wait or check)"

echo "== tools on this PC"
for t in jq curl ab python3; do command -v "$t" >/dev/null && ok "$t present" || warn "$t missing"; done
python3 -c 'import matplotlib' 2>/dev/null && ok "matplotlib present" || warn "matplotlib missing (graph is made on another PC?)"

if [ "${1:-}" = "--isolasi" ]; then
  echo "== isolation (2 new test customers)"
  if python3 "$REPO/saas/cek_isolasi.py" "http://$LAB:${port:-47100}" | tail -3; then ok "cek_isolasi.py passed"; else fail "cek_isolasi.py failed"; fi
fi

echo
echo "Not checked here (look in the browser): runner server03 Idle, top 'saas' Actions run green, package public."
echo "Result: $fails FAIL, $warns WARN"
[ "$fails" = 0 ]
