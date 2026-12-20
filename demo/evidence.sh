#!/usr/bin/env bash
# demo/evidence.sh - run a command and save its output in evidence/ with every IP hidden.
#   demo/evidence.sh d1-hubctl-nodes.txt sudo /opt/fp-kel-1/cloud2023/vdc-cluster/cluster.sh hubctl nodes
#   demo/evidence.sh d3-iac-run1.txt ./paas/iac/deploy-app.sh iac-coba "$IMG" 2
# The output also shows on screen. Afterwards it checks the file holds no IP address.
set -uo pipefail
REPO="$(cd "$(dirname "$0")/.." && pwd)"
[ $# -ge 2 ] || { echo "use: demo/evidence.sh <file-in-evidence/> <command...>"; exit 2; }
name="$1"; shift
dest="$REPO/evidence/$name"; mkdir -p "$(dirname "$dest")"
lab="${LAB:-__no_lab__}"
"$@" 2>&1 | sed -E "s/$lab/<lab-pc>/g; s/([0-9]{1,3}\.){3}[0-9]{1,3}/<ip>/g" | tee "$dest"
rc=${PIPESTATUS[0]}
if grep -nE '([0-9]{1,3}\.){3}[0-9]{1,3}' "$dest"; then
  echo "WARN: $dest still contains an IP address (lines above)"
else
  echo "saved: evidence/$name (no IP addresses)"
fi
exit "$rc"
