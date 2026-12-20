#!/usr/bin/env bash
# demo/d3-check.sh - the D3 demo step as a rehearsal: deploy a fresh app with the CLI,
# 2 replicas, open /health from this PC, check a second deploy is 'unchanged', then delete it.
#   source demo/env.sh
#   demo/d3-check.sh                  # uses the SaaS image (already on the hosts, port 8000)
#   APP=demo-x demo/d3-check.sh       # other name
# The app is always deleted at the end, also after a failure or Ctrl-C.
set -uo pipefail
REPO="$(cd "$(dirname "$0")/.." && pwd)"
: "${LAB:?run: source demo/env.sh}" "${VDC_USER:?}" "${VDC_PASS:?}"
paas() { PYTHONPATH="$REPO${PYTHONPATH:+:$PYTHONPATH}" python3 -m paas.cli.paas "$@"; }
APP="${APP:-d3-check}"
IMG="${IMG:-$(paas image saas)}"
[ -n "$IMG" ] || { echo "FAIL: could not read the saas image (is 'saas' in paas list?)"; exit 1; }

cleanup() { echo "== cleanup"; paas delete "$APP" >/dev/null 2>&1 && echo "deleted $APP" || echo "nothing to delete for $APP"; }
trap cleanup EXIT

[ -n "$(paas list | awk -v a="$APP" '$1==a')" ] && { echo "FAIL: '$APP' already exists; pick another APP= or delete it first"; trap - EXIT; exit 1; }

echo "== deploy $APP ($IMG), 2 replicas"
timeout 900 bash -c "$(declare -f paas); paas deploy '$APP' '$IMG' && paas scale '$APP' 2" \
  || { echo "FAIL: deploy/scale did not finish in 15 min (stuck image pull?)"; exit 1; }
paas list | awk -v a="$APP" 'NR==1 || $1==a'

url="$(paas url "$APP" | sed "s/<lab-pc>/$LAB/" | tail -1)"
h="$(curl -s -m 5 -o /dev/null -w '%{http_code}' "${url%/}/health")"
[ "$h" = 200 ] && echo "OK  /health 200 at ${url//$LAB/<lab-pc>}" || echo "FAIL /health $h at ${url//$LAB/<lab-pc>}"

echo "== second deploy, same image"
again="$(paas deploy "$APP" "$IMG" 2>&1)"; echo "$again"
grep -q unchanged <<<"$again" && echo "OK  second deploy unchanged" || echo "FAIL second deploy changed something"
