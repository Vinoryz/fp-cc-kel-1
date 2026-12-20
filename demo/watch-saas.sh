#!/usr/bin/env bash
# demo/watch-saas.sh - live view for the laptop pull: one line per second with the HTTP code
# and the replica that answered; prints how long an outage lasted when it ends.
#   demo/watch-saas.sh                 # http://$LAB:47100/
#   PORT=47101 demo/watch-saas.sh      # another app
#   demo/watch-saas.sh evidence/laptop-pull.log   # also save it (IPs hidden)
# Stop with Ctrl-C; it prints a summary.
set -uo pipefail
: "${LAB:?run: source demo/env.sh  (or export LAB=<lab PC address>)}"
URL="http://$LAB:${PORT:-47100}/"
LOGF="${1:-}"
down_since=""; total=0; bad=0; longest=0

out() { if [ -n "$LOGF" ]; then echo "$1" | tee -a "$LOGF"; else echo "$1"; fi; }
summary() {
  echo
  out "== $(date +%T) summary: $total requests, $bad not 200, longest outage ${longest}s"
  exit 0
}
trap summary INT TERM

[ -n "$LOGF" ] && out "== watch-saas start $(date '+%F %T'), url http://<lab-pc>:${PORT:-47100}/"
while true; do
  hdr="$(curl -s -m 2 -D - -o /dev/null "$URL" 2>/dev/null)"
  codev="$(awk 'NR==1{print $2}' <<<"$hdr")"; codev="${codev:-000}"
  rep="$(awk 'tolower($1)=="x-replica:"{print $2}' <<<"$hdr" | tr -d '\r')"
  now="$(date +%s)"; total=$((total+1))
  if [ "$codev" = 200 ]; then
    if [ -n "$down_since" ]; then
      d=$((now - down_since)); [ "$d" -gt "$longest" ] && longest=$d
      out "$(date +%T) 200 ${rep:+replica=$rep}   <-- back after ${d}s"
      down_since=""
    else
      out "$(date +%T) 200 ${rep:+replica=$rep}"
    fi
  else
    bad=$((bad+1)); [ -z "$down_since" ] && down_since=$now
    out "$(date +%T) $codev   DOWN for $((now - down_since))s"
  fi
  sleep 1
done
