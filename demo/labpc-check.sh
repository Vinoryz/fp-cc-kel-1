#!/usr/bin/env bash
# demo/labpc-check.sh - is the data center ready? Run ON THE LAB PC (ssh labpc), as an account with sudo.
#   bash /opt/fp-kel-1/fp-cc-kel-1/demo/labpc-check.sh
# Checks: every spoke Ready, laptops' WireGuard handshakes recent, cloud + edge + services up,
# paas-db1 on the lab PC, container hosts of tenant paas spread over different laptops,
# and enough free spoke RAM for a new container host. Read-only: changes nothing.
set -uo pipefail
KIT="${KIT:-/opt/fp-kel-1/cloud2023/vdc-cluster}"
c() { sudo "$KIT/cluster.sh" "$@" | tr -d '\r'; }   # hubctl prints CRLF line ends on some commands

fails=0; warns=0
ok()   { printf '  \033[32mOK  \033[0m %s\n' "$*"; }
warn() { printf '  \033[33mWARN\033[0m %s\n' "$*"; warns=$((warns+1)); }
fail() { printf '  \033[31mFAIL\033[0m %s\n' "$*"; fails=$((fails+1)); }
sudo -v || { echo "needs sudo"; exit 1; }

echo "== nodes"
nodes="$(c hubctl nodes)"
notready="$(awk 'NR>1 && $4!="Ready"{print $1}' <<<"$nodes" | xargs)"
total="$(awk 'NR>1' <<<"$nodes" | wc -l)"
[ -z "$notready" ] && ok "all $total nodes Ready" || fail "NotReady: $notready (on that laptop: sudo ./cluster.sh boot)"
# laptops (host 2-6) with a spoke that has >= 1024 MB free = room for a new container host
roomy="$(awk 'NR>1 && $1 ~ /^hv[2-9]/ && $4=="Ready" {split($6,m,"/"); if (m[1]+0 >= 1024) print substr($1,3,1)}' <<<"$nodes" | sort -u | xargs)"
n_roomy="$(wc -w <<<"$roomy")"
[ "$n_roomy" -ge 3 ] && ok "laptops with a spoke >= 1024 MB free: $roomy" || warn "only laptops [$roomy] have a spoke >= 1024 MB free (scaling needs room)"

echo "== laptops (WireGuard)"
while read -r pc hs1 hs2; do
  case "$hs1" in
    never) fail "host $pc: handshake never (laptop off or key mismatch)";;
    *s) [ "${hs1%s}" -le 180 ] && ok "host $pc: handshake $hs1 ago" || warn "host $pc: handshake $hs1 ago";;
    *m) [ "${hs1%m}" -le 3 ] && ok "host $pc: handshake $hs1 ago" || warn "host $pc: handshake $hs1 ago (asleep? network?)";;
    *) warn "host $pc: handshake '$hs1 $hs2'";;
  esac
done < <(c host remote list | awk 'NR>1{print $1, $5, $6}')

echo "== services"
grep -qE '^ *api +running' <<<"$(c cloud status)" && ok "cloud API running" || fail "cloud API not running (vdc cloud start)"
edge="$(c edge status 2>/dev/null)"
grep -q 'allowed from' <<<"$edge" && ok "edge up, $(grep -o 'allowed from.*' <<<"$edge" | cut -c1-60)..." || fail "edge status shows no allow list (vdc edge up)"
for s in vdc-portal vdc-containers vdc-meter; do
  [ "$(systemctl is-active "$s")" = active ] && ok "$s active" || fail "$s not active (sudo systemctl restart $s)"
done

echo "== placement"
vms="$(c hubctl vms)"
db="$(awk '$1=="paas-db1"{print $3, $NF}' <<<"$vms")"
case "$db" in
  hv1*running) ok "paas-db1 on the lab PC ($db)";;
  "") fail "paas-db1 not found";;
  *) fail "paas-db1 is at '$db' (should be hv1xx, running)";;
esac
ctr="$(awk '$1 ~ /^ctr-paas-/ {print $1, $3}' <<<"$vms")"
if [ -n "$ctr" ]; then
  echo "$ctr" | sed 's/^/       /'
  dup="$(awk '{print substr($2,3,1)}' <<<"$ctr" | sort | uniq -d | xargs)"
  [ -z "$dup" ] && ok "every ctr-paas host on a different machine" || warn "more than one ctr-paas host on host(s): $dup"
  [ -n "$(awk '$2 ~ /^hv1/' <<<"$ctr")" ] && warn "a ctr-paas host is on the lab PC (planned: lab PC = hub + paas-db1 only)"
else
  warn "no ctr-paas container hosts"
fi

echo
echo "Result: $fails FAIL, $warns WARN"
[ "$fails" = 0 ]
