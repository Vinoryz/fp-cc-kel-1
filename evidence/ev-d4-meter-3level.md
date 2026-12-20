# D4: metering tiga level yang cocok (tenant `paas`)

Periode: 20 Des 2026, 17.52–18.44 WIB (10:52–11:44 UTC), sejak `vdc-meter` memakai 6 metrik.
Meter mengambil sampel tiap 5 menit, jadi periode ini berisi **11 putaran**.

Sumber data (semua di `evidence/`, IP disensor):

| File | Isi |
| --- | --- |
| `ev-d4-3level-meter.json` | `vdc_meter.py --report --tenant paas --since 2026-12-20T10:52Z` |
| `ev-d4-3level-hosts-paas.json` | container host tenant `paas` dari add-on (vCPU, isi) |
| `ev-d4-3level-containers-paas.json` | container tenant `paas` dan host-nya, saat data diambil |
| `ledger/kit-usage.json`, `ledger/meter.json` | VM-hours menurut kit dan menurut meter, sejak 1 Des |

## Level 1: IaaS, VM-hours container host

| Container host | Node (laptop) | VM-hours | vCPU | Kapasitas (vCPU-hour) | Isi saat data diambil |
| --- | --- | --- | --- | --- | --- |
| `ctr-paas-1` | hv201 (laptop 2) | 0.9167 | 2 | 1.8333 | `saas-14`, `saas-rt` |
| `ctr-paas-2` | hv402 (laptop 4) | 0.9167 | 2 | 1.8333 | `saas-15` |
| `ctr-paas-3` | hv301 (laptop 3), dibuat 18.11 WIB | 0.5833 | 2 | 1.1667 | kosong (cadangan) |
| `ctr-paas-4` | hv501 (laptop 5), dibuat 18.14 WIB | 0.5000 | 2 | 1.0000 | kosong (cadangan) |
| **Total container host** | | **2.9167** | | **5.8333** | |
| `paas-db1` (VM database, bukan container host) | hv102 (PC lab) | 0.9167 | | | PostgreSQL |

Dicek silang dengan tagihan kit (`ledger/kit-usage.json` vs `ledger/meter.json`, sejak 1 Des):
`ctr-paas-1` 8.25 vs 8.42 jam, `ctr-paas-2` 7.83 vs 7.92, `ctr-paas-3` 5.42 vs 5.58,
`ctr-paas-4` 3.75 vs 3.67, `paas-db1` 4.25 vs 4.33. Selisihnya paling banyak 2 sampel (0.17 jam),
karena sampler kit dan meter berjalan dengan jadwal 5 menit masing-masing.

## Level 2: CaaS, vCPU-hours container

| Container | vCPU | vCPU-hours | Putaran tercatat |
| --- | --- | --- | --- |
| `saas-10` | 0.5 | 0.2083 | 5 |
| `saas-11` | 0.5 | 0.2083 | 5 |
| `saas-12` | 0.5 | 0.1250 | 3 |
| `saas-13` | 0.5 | 0.1250 | 3 |
| `saas-14` | 0.5 | 0.1667 | 4 |
| `saas-15` | 0.5 | 0.1250 | 3 |
| `saas-rt` (router) | 0.25 | 0.2292 | 11 |
| **Total** | | **1.1875** | |

Cocok dengan level 1:

- Replika berganti nama karena pipeline melakukan *rolling update* (`saas-10/11` → `saas-12/13` → `saas-14/15`),
  tetapi jumlah putaran replika = 5+5+3+3+4+3 = **23 = 2 replika × 11 putaran + 1** putaran tumpang-tindih
  saat *rolling update*. Router tercatat di **11 dari 11** putaran.
- Hitung ulang: 11 putaran × (2 × 0.5 + 0.25) vCPU × 5/60 jam = 1.1458, ditambah 1 putaran tumpang-tindih
  0.5 × 5/60 = 0.0417, total **1.1875**, sama dengan meter.
- Setiap container berjalan di dalam container host yang VM-hours-nya tercatat. Per host, isinya paling
  banyak 0.75 vCPU (router + 1 replika) dari 2 vCPU.
- Pemakaian kapasitas: 1.1875 / 5.8333 = **20%**, atau 32% kalau dua host cadangan tidak dihitung.
  `ctr-paas-3` dan `ctr-paas-4` sengaja disiapkan kosong di laptop 3 dan 5, supaya `paas heal`/`paas scale`
  saat laptop dicabut tidak menunggu ±9 menit untuk host baru (`ev-sebaran-saas-fase7.txt`). Biaya cadangan
  itu tetap ditagih ke tenant `paas`: 1.0833 VM-hour di periode ini.

## Level 3: PaaS dan SaaS, app-hours dan request

**App-hours.** `app:saas` = **0.9167** app-hour = 11 putaran. Ini sama dengan jam hidup router
`saas-rt` di level 2: 0.2292 vCPU-hour / 0.25 vCPU = **0.9167 jam**.

**Request.** Router (`app-requests`) menghitung **108** request. Aplikasi menghitung per pelanggan:

| Pelanggan | Request |
| --- | --- |
| `_anonim` (tanpa login: halaman depan, `/health`, smoke test pipeline, pembacaan `/internal/usage` oleh meter) | 71 |
| `tokoa-f72d56` | 14 |
| `klinikb-f72d56` | 12 |
| `organisasikedua` | 3 |
| `organisasikedua-74f09c` | 1 |
| `organisasipertama` | 1 |
| **Jumlah** | **102** |

Hubungannya: **router = jumlah per pelanggan + pembacaan `/nginx_status` oleh meter − request yang hilang
saat router diganti**.

- Setiap putaran, skrip meter membaca `/nginx_status`. Router menghitung pembacaan itu, aplikasi tidak
  (jawabannya dari router sendiri): **+11**.
- Pukul 18.27 WIB pipeline men-deploy versi baru, dan router `saas-rt` dibuat ulang. Penghitung router baru
  mulai dari 0. Request yang masuk ke router lama setelah pembacaan terakhirnya (misalnya smoke test pipeline)
  sampai ke aplikasi, tetapi tidak sempat terbaca dari router lama: **−5**.
- 102 + 11 − 5 = **108**.

Pembuktian tanpa pergantian router (uji `--check` 20 Des 17.50 WIB): 20 request dari laptop menghasilkan
router **22** dan `saas:_anonim` **21**. Selisih 1 adalah satu pembacaan `/nginx_status` pada putaran itu.

## Tagihan tenant `paas` di periode ini

| Sumber | Biaya |
| --- | --- |
| Kit, per flavor: container host 2.9167 jam × $0.02 + `paas-db1` 0.9167 jam × $0.01 | $0.0675 |
| Meter add-on: app-hours $0.0046 + request $0.0011 + vCPU container $0.0119 | $0.0176 |
| VM-hours (harga 0, sudah ditagih kit) dan request per pelanggan (harga 0, sudah lewat request router) | $0 |
| **Total** | **$0.0851** |

Batasan: meter mengambil sampel tiap 5 menit, jadi resource yang hidup kurang dari 5 menit bisa tidak
tercatat (lihat `ev-d4-requests.txt`). Harga `PaaS app requests` tampil `$0.0000` di portal karena portal
membulatkan ke 4 desimal; harga sebenarnya $0.00001 per request ($0.01 per 1000).
