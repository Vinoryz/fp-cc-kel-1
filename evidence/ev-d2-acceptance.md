# D2 acceptance test, 2026-12-18

Pelanggan: Rayhan (James). Tenant: `pelanggan1`, user `pel1-admin` (tenant admin).
Provider: Sasuke (R3). Mesin pelanggan: laptop Rayhan lewat WiFi kampus.
Semua jam dalam WIB. Sumber jam: API pelanggan lewat portal (`ev-d2-p3-container.json`,
`ev-d2-billing-pelanggan1.json`) dan team log provider (jam UTC + 7).

| Jam (WIB) | Langkah | Hasil | Catatan |
|---|---|---|---|
| 16:45 | Onboarding oleh provider | - | tenant `pelanggan1` dan akun `pel1-admin` dibuat; password lewat DM |
| - | P1 login portal sebagai `pel1-admin` | lulus | |
| sebelum 17:11 | P2 tambah SSH key (Access → SSH keys) | lulus | key `kel-1-rayhan-laptop` (ED25519) tercatat di tenant |
| 17:11 | P3 run container `web`, `nginx:alpine`, 0.5 vCPU, 256 MB, port 80, Campus ports | lulus | container host `ctr-pelangga-1` (medium) dibuat otomatis, ditaruh scheduler `perlaptop` (mode active) |
| 17:14 | P3 selesai | lulus | job `container-create` finished dalam 2 menit 42 detik; campus port `<lab-pc>:47001` → `ctr-pelangga-1:20000` → container `:80` |
| sebelum 18:05 | P4 buka `<lab-pc>:47001` dari WiFi kampus | **gagal** | timeout; portal `:8080` terbuka. Sebab: subnet WiFi kampus belum ada di `EDGE_ALLOW` (edge membuang paketnya) |
| 18:05–18:08 | Perbaikan provider | - | subnet WiFi kampus ditambahkan ke `EDGE_ALLOW`, edge down/up. Entri ternyata salah ketik (rentang lain) |
| - | P4 diulang | **gagal** | masih timeout karena entri salah ketik |
| 18:22–18:23 | Perbaikan provider | - | entri dibetulkan, edge down/up |
| setelah 18:23 | P4 diulang (browser) | lulus | halaman **Welcome to nginx!** |
| 18:43 | P4 dicek lagi (`curl`) | lulus | `<title>Welcome to nginx!</title>` |
| 18:43 | P5 Billing | lulus | Container vCPU-hours muncul; rincian di bawah |

**Hasil: lulus.** Satu langkah gagal (P4) karena layanan provider (aturan edge), diperbaiki di
sisi provider, lalu langkah itu diulang dan lulus. Tidak ada bantuan lain selain onboarding.

## Tagihan pelanggan1 sampai 18:43 WIB

| Sumber | Baris | Jumlah | Biaya |
|---|---|---|---|
| Kit (jam VM) | `ctr-pelangga-1`, medium | 1.5 VM-hour | $0.0300 |
| Meter add-on | Container vCPU-hours, `ctr:web` | 0.7083 vCPU-hour | $0.0071 |
| Meter add-on | VM-hours, `ctr-pelangga-1` | 1.5 VM-hour | $0.0000 (sudah ditagih kit, tidak dihitung dua kali) |
| **Total** | | | **$0.0371** |

Tarif berjalan saat itu: container $0.005/jam (0.5 vCPU × $0.01) + container host medium $0.02/jam
= **$0.025/jam**, sesuai katalog.

## Catatan

- Gagal P4 adalah temuan provider: `EDGE_ALLOW` hanya berisi rentang VPN dan subnet lab, jadi
  pelanggan di WiFi kampus tidak bisa membuka campus port. Perbaikannya tercatat di team log
  (11:05–11:08 dan 11:22–11:23 UTC), dijalankan oleh Rayhan atas nama R2.
- Laptop pelanggan juga host 5 cluster. Jalur ke port 47001 tetap lewat WiFi dan edge seperti
  PC lain di kampus, tetapi container host `ctr-pelangga-1` berjalan di host lain, bukan di laptop ini.

## Bukti

- `ev-d2-p3-container.json`: container, container host, log job, job VM, campus port.
- `ev-d2-billing-pelanggan1.json`: tagihan kit (`/tenant/usage`) dan meter (`/addon/usage`).
- Diambil sebagai `pel1-admin` lewat portal dengan `d2-collect.sh` (hanya GET; IP disensor).
