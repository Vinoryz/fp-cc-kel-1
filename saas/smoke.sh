#!/usr/bin/env bash
# Smoke test: ./smoke.sh http://<lab-pc>:47xxx
# Tanpa database (uji saas-coba): ./smoke.sh --tanpa-db http://<lab-pc>:47xxx
set -euo pipefail
paths=(/health / /ready)
if [ "${1:-}" = "--tanpa-db" ]; then paths=(/health /); shift; fi
base=${1:?"pakai: ./smoke.sh [--tanpa-db] URL"}
base=${base%/}
for path in "${paths[@]}"; do
  code=000
  for _ in $(seq 10); do
    code=$(curl -s -o /dev/null -m 10 -w '%{http_code}' "$base$path" || true)
    [ "$code" = 200 ] && break
    sleep 2
  done
  echo "$path $code"
  [ "$code" = 200 ] || { echo "GAGAL: $path menjawab $code"; exit 1; }
done
echo "SMOKE OK"
