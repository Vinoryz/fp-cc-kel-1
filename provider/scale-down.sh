#!/usr/bin/env bash
# scale-down.sh — Kelompok 1 (Kobe)
# Menghapus container host (ctr-<tenant>-N) yang KOSONG: tanpa container dan tanpa stack.
# Ini sisi "kembali kecil" dari rapid elasticity: scale-up dilakukan add-on
# vdc-containers secara otomatis (--max-hosts), scale-down dilakukan skrip ini.
#
# Pemakaian (token tenant-admin dari tenant yang host-nya mau dirapikan):
#   export ADDON=http://<lab-pc>:8080/addon/containers
#   export T=<access_token dari /auth/token>
#   ./scale-down.sh --dry-run          # lihat dulu apa yang akan dihapus
#   ./scale-down.sh                    # hapus sungguhan
#
# Opsi:
#   --dry-run       hanya tampilkan rencana, tidak menghapus apa pun
#   --keep N        sisakan minimal N host untuk tenant ini (default 1, supaya
#                   container berikutnya tidak menunggu host baru di-boot)
#   --min-age M     jangan hapus host yang umurnya < M menit (default 10), supaya
#                   host yang baru dibuat dan belum sempat diisi tidak ikut terhapus
#
# Aturan keamanan:
#   - hanya host berstatus "ready" yang dipertimbangkan (bukan yang sedang dibuat/error)
#   - host yang masih punya container atau stack TIDAK PERNAH dihapus
#   - host terbaru dihapus lebih dulu; host tertua dipertahankan
#   - API sendiri juga menolak menghapus host yang tidak kosong (lapisan kedua)

set -euo pipefail

ADDON=${ADDON:-}
DRY=0
KEEP=1
MIN_AGE=10

usage() { sed -n '2,25p' "$0" | sed 's/^# \{0,1\}//'; }

while [ $# -gt 0 ]; do
  case $1 in
    --dry-run) DRY=1 ;;
    --keep)    KEEP=${2:?--keep butuh angka}; shift ;;
    --min-age) MIN_AGE=${2:?--min-age butuh angka}; shift ;;
    -h|--help) usage; exit 0 ;;
    *) echo "opsi tidak dikenal: $1" >&2; usage >&2; exit 2 ;;
  esac
  shift
done

[ -n "$ADDON" ] || { echo "set dulu: export ADDON=http://<lab-pc>:8080/addon/containers" >&2; exit 2; }
[ -n "${T:-}" ]  || { echo "set dulu: export T=<token> (login via /auth/token)" >&2; exit 2; }
command -v jq >/dev/null || { echo "jq belum terpasang" >&2; exit 2; }

TMP=$(mktemp); trap 'rm -f "$TMP"' EXIT

code=$(curl -s -o "$TMP" -w '%{http_code}' "$ADDON/hosts" -H "Authorization: Bearer $T")
[[ $code == 200 ]] || { echo "gagal membaca daftar host (HTTP $code): $(cat "$TMP")" >&2; exit 1; }
HOSTS=$(cat "$TMP")

TOTAL=$(jq length <<<"$HOSTS")
NOW=$(date -u +%s)
remaining=$TOTAL
deleted=0

echo "== scale-down $( [ $DRY = 1 ] && echo '(dry-run)' ) — $(date '+%F %T')"
echo "   host saat ini: $TOTAL   sisakan minimal: $KEEP   umur minimal: ${MIN_AGE}m"

jq -r '.[] | select(.status!="ready" or (.containers|length)>0 or (.stacks|length)>0)
       | "   pertahankan \(.name): status=\(.status), \(.containers|length) container, \(.stacks|length) stack"' <<<"$HOSTS"

while IFS=$'\t' read -r name created; do
  [ -n "$name" ] || continue
  age=$(( (NOW - $(date -u -d "$created" +%s)) / 60 ))
  if [ "$age" -lt "$MIN_AGE" ]; then
    echo "   lewati $name: umur ${age}m < ${MIN_AGE}m"; continue
  fi
  if [ "$remaining" -le "$KEEP" ]; then
    echo "   lewati $name: kosong, tapi disisakan (--keep $KEEP)"; continue
  fi
  if [ $DRY = 1 ]; then
    echo "   [dry-run] akan hapus $name (kosong, umur ${age}m)"
  else
    code=$(curl -s -o "$TMP" -w '%{http_code}' -X DELETE "$ADDON/hosts/$name" -H "Authorization: Bearer $T")
    if [[ $code == 2* ]]; then
      echo "   hapus $name: OK (HTTP $code)"
    else
      echo "   hapus $name: GAGAL (HTTP $code) $(cat "$TMP")"; continue
    fi
  fi
  remaining=$((remaining - 1)); deleted=$((deleted + 1))
done < <(jq -r 'map(select(.status=="ready" and (.containers|length)==0 and (.stacks|length)==0))
                | sort_by(.created) | reverse | .[] | [.name, .created] | @tsv' <<<"$HOSTS")

echo "== selesai: $( [ $DRY = 1 ] && echo 'akan dihapus' || echo 'dihapus' ) $deleted host, tersisa $remaining host"
