# Catatan Tim (SaaS Kelompok 1)

Aplikasi notes multi-tenant. Setiap organisasi mendaftar sendiri dan hanya bisa melihat catatannya sendiri.
Python (Flask + gunicorn), data di Postgres, port **8000**.

## Tes di laptop

Butuh Docker atau Podman, `curl`, dan `python3`.

```bash
./lokal.sh          # build, unit test, 2 replika + Postgres, cek isolasi data
./lokal.sh bersih   # hapus container percobaan
```

## Env

| Nama | Isi |
| --- | --- |
| `DATABASE_URL` | `postgresql://saas:<password>@<ip-paas-db1>:5432/saas` |
| `SECRET_KEY` | teks acak, **harus sama di semua replika**: `openssl rand -hex 32` |
| `USAGE_TOKEN` | teks acak untuk `/internal/usage` |

Password hanya boleh huruf dan angka (mis. `openssl rand -hex 16`), supaya aman ditulis di dalam URL.
Jangan commit nilainya. Tanpa env, hanya `/` dan `/health` yang jalan (cukup untuk uji `saas-coba`).

## Alamat untuk tim

| Alamat | Untuk |
| --- | --- |
| `/health` | 200 selama proses hidup, tidak butuh database |
| `/ready` | 200 kalau env lengkap dan database menjawab, selain itu 503 |
| `/internal/usage` | total request per pelanggan (metering) |

Setiap jawaban membawa header `X-Replica`, jadi pembagian beban router bisa dilihat:
`curl -sI http://<lab-pc>:47xxx/ | grep -i x-replica`

## Build dan push

Nama akun di GHCR harus huruf kecil semua.

```bash
docker build --platform linux/amd64 --build-arg APP_VERSION=1 -t ghcr.io/<akun>/saas:1 .
docker push ghcr.io/<akun>/saas:1
```

Setelah push pertama, ubah package menjadi **public** di GitHub.

## Cek setelah deploy

```bash
./smoke.sh http://<lab-pc>:47xxx              # /health, /, /ready
./smoke.sh --tanpa-db http://<lab-pc>:47xxx   # untuk saas-coba
python3 cek_isolasi.py http://<lab-pc>:47xxx  # bukti D4: dua pelanggan terpisah
```

`cek_isolasi.py` membuat dua pelanggan percobaan baru setiap dijalankan.

## Untuk Davin: database `paas-db1`

```sql
CREATE ROLE saas LOGIN PASSWORD '<password>';
CREATE DATABASE saas OWNER saas ENCODING 'UTF8' TEMPLATE template0;
```

- Aplikasi membuat tabelnya sendiri saat pertama dipakai, jadi `saas` harus pemilik database.
- Postgres harus menerima koneksi dari subnet tenant `paas`: `listen_addresses` dan `pg_hba.conf`.
- Setiap replika memakai maksimal 8 koneksi (2 worker x 4).

## Untuk Rayhan: request per pelanggan

```bash
curl -s -H "Authorization: Bearer $USAGE_TOKEN" http://<lab-pc>:47xxx/internal/usage
# {"requests": {"_anonim": 120, "toko-maju": 45}}
```

- Angkanya total sejak awal dan tidak kembali ke 0 saat replika diganti. Untuk metering, hitung selisih antar pembacaan.
- `_anonim` = request tanpa login (halaman utama, `/health`, load test). Ikutkan supaya jumlahnya cocok dengan router.
- Angka bisa tertinggal sampai 5 detik. Yang tidak terhitung di sini: pembacaan `/nginx_status` dan request yang tidak sampai ke replika.

## Pipeline

Lint dan unit test: `docker build --target test -t saas:tes .`, lalu jalankan image itu dengan `TEST_DATABASE_URL`
ke Postgres khusus tes. **Isi database tes dihapus di setiap tes.** Contoh lengkapnya ada di `lokal.sh`.
