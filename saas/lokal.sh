#!/usr/bin/env bash
# Tes di laptop dengan Docker atau Podman.
#   ./lokal.sh          build, unit test, jalankan 2 replika + Postgres, cek semuanya
#   ./lokal.sh bersih   hapus container percobaan
set -euo pipefail
cd "$(dirname "$0")"

IMAGE=localhost/saas:lokal
PG=docker.io/library/postgres:16-alpine
DB=postgresql://postgres@127.0.0.1:54329

bersih() {
  # Satu per satu: "podman rm -f a b c" melewati semuanya kalau salah satu belum ada.
  for c in catatan-1 catatan-2 catatan-db; do docker rm -f -v "$c" >/dev/null 2>&1 || true; done
}
if [ "${1:-}" = bersih ]; then bersih; echo "Container percobaan dihapus."; exit 0; fi

tunggu_db() {
  for _ in $(seq 40); do
    docker exec catatan-db psql -h 127.0.0.1 -p 54329 -U postgres -qc 'select 1' >/dev/null 2>&1 && return
    sleep 1
  done
  echo "Postgres tidak mau start:"; docker logs catatan-db | tail; exit 1
}

echo "== 1. Build image"
docker build -q --platform linux/amd64 --target test -t localhost/saas:tes .
docker build -q --platform linux/amd64 --build-arg APP_VERSION=lokal -t "$IMAGE" .

echo "== 2. Postgres percobaan (hanya bisa dibuka dari laptop ini)"
bersih
docker run -d --name catatan-db --network host -e POSTGRES_HOST_AUTH_METHOD=trust "$PG" \
  -c listen_addresses=127.0.0.1 -c port=54329 >/dev/null
tunggu_db
docker exec catatan-db createdb -h 127.0.0.1 -p 54329 -U postgres tes
docker exec catatan-db createdb -h 127.0.0.1 -p 54329 -U postgres app

echo "== 3. Lint dan unit test"
docker run --rm --network host -e TEST_DATABASE_URL="$DB/tes" localhost/saas:tes

echo "== 4. Dua replika dengan SECRET_KEY yang sama"
KEY=$(head -c 32 /dev/urandom | od -An -tx1 | tr -d ' \n')
for n in 1 2; do
  docker run -d --name "catatan-$n" --network host --memory 400m \
    -e BIND="127.0.0.1:800$n" -e REPLICA_NAME="catatan-$n" \
    -e DATABASE_URL="$DB/app" -e SECRET_KEY="$KEY" -e USAGE_TOKEN=token-lokal "$IMAGE" >/dev/null
done
./smoke.sh http://127.0.0.1:8001
./smoke.sh http://127.0.0.1:8002

echo "== 5. Isolasi data, request bergantian ke kedua replika"
python3 cek_isolasi.py http://127.0.0.1:8001 http://127.0.0.1:8002

echo "== 6. /health saat Postgres mati"
docker stop catatan-db >/dev/null
./smoke.sh --tanpa-db http://127.0.0.1:8001
docker start catatan-db >/dev/null
tunggu_db
./smoke.sh http://127.0.0.1:8001

echo
echo "SEMUA LULUS. Coba sendiri di http://127.0.0.1:8001 dan http://127.0.0.1:8002"
echo "Kalau sudah selesai: ./lokal.sh bersih"
