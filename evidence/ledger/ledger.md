# Contribution ledger (bab 6 laporan)

Pertanyaan tugas: *for each laptop, the VM-hours it hosted vs the VM-hours its owner's work used. Is the sharing fair?*

Penyusun: Rayhan (R4, metering). Periode: 13 Des s.d. 20 Des 2026 18.46 WIB (batas data tagihan kit).
Semua angka dihitung ulang dari file di folder ini; tidak ada angka yang diketik tangan.

## 1. Data yang dipakai

| File | Isi | Sumber |
|---|---|---|
| `kit-usage.json` | VM-hours dan biaya per VM (tagihan resmi kit), 1–20 Des | `GET /provider/usage` |
| `vm-rounds.csv` | VM-hours per putaran meter (5 menit), 17–20 Des | `meter.db` di PC lab, dibaca *read-only* |
| `sched-log.txt` | kapan setiap VM ditaruh di node mana | `hubctl sched log` |
| `nodes.txt`, `vms.txt` | keadaan node dan VM saat data diambil | `hubctl nodes`, `hubctl vms` |
| `ledger-rincian.csv` | hasil: VM-hours per VM, node, periode, dan pemakainya | dibuat dari empat file di atas |

## 2. Cara menghitung

1. **Total jam per VM = tagihan kit** (`kit-usage.json`), supaya ledger sama dengan invoice: total 43.84 VM-hour, $0.8105.
2. **Node tempat VM berjalan** diambil dari `sched-log.txt`. Setiap putaran meter dicocokkan dengan penempatan terakhir VM itu sebelum jam putaran. Ini perlu karena nama VM dipakai ulang di node lain. Contoh: `ctr-paas-1` mula-mula di hv101 (PC lab), lalu dibuat ulang di hv201 (laptop 2) pada 20 Des 16.59 WIB.
3. Untuk VM yang pernah berpindah node (`ctr-paas-1`, `ctr-paas-3`, `ctr-paas-4`, `paas-db1`, `ctr-uji-2`), jam tagihan kit dibagi ke tiap node menurut porsi putaran meter di node itu.
4. Jam sebelum meter berjalan (sebelum 17 Des 13.17 WIB) = tagihan kit dikurangi jam meter. Ini hanya terjadi pada `uji-d1` dan `ctr-uji-1`, yang masing-masing hanya pernah berada di satu node, jadi tempatnya pasti.
5. **Mesin** = angka pertama nama node: hv1xx = PC lab, hv2xx = laptop 2, dan seterusnya (lihat `provider/host-plan.md`).
6. **Dipakai oleh** = pekerjaan siapa yang membuat VM itu ada (aturan di bagian 4).

## 3. Hasil per mesin

| Mesin | Pemilik | Spoke | Di-host (VM-hour) | Dipakai pemilik (VM-hour) | Selisih | Porsi di-host | Porsi spoke |
|---|---|---|---:|---:|---:|---:|---:|
| PC lab | - (hub, selalu menyala) | hv101, hv102 | 9.97 | 0.00 | +9.97 | 23% | 17% |
| Laptop 2 | Davin (Romeo) | hv201, hv202, hv203 | 5.98 | 7.49 | -1.51 | 14% | 25% |
| Laptop 3 | Afel (Ronaldo) | hv301 | 1.75 | 5.90 | -4.15 | 4% | 8% |
| Laptop 4 | Naruto (Sasuke) | hv401, hv402 | 16.33 | 12.80 | +3.53 | 37% | 17% |
| Laptop 5 | Rayhan (James) | hv501, hv502 | 6.58 | 8.82 | -2.24 | 15% | 17% |
| Laptop 6 | Rafi (Kobe) | hv601, hv602 | 3.24 | 8.83 | -5.59 | 7% | 17% |
| **Total** | | 12 spoke | **43.84** | **43.84** | 0.00 | 100% | 100% |

*Porsi spoke* = jumlah spoke mesin itu dibagi 12 spoke, sebagai gambaran kapasitas yang disumbangkan. Semua spoke berukuran sama (sekitar 2 GB RAM).

Dalam uang, memakai harga katalog kit (medium $0.02, small $0.01, tiny $0.005 per VM-hour):

| Mesin | Pemilik | Kredit (harga VM yang di-host) | Tagihan (VM yang dipakai) | Saldo |
|---|---|---:|---:|---:|
| PC lab | - (hub, selalu menyala) | $0.1639 | $0.0000 | +$0.1639 |
| Laptop 2 | Davin (Romeo) | $0.0992 | $0.1174 | -$0.0182 |
| Laptop 3 | Afel (Ronaldo) | $0.0351 | $0.1095 | -$0.0745 |
| Laptop 4 | Naruto (Sasuke) | $0.3267 | $0.2475 | +$0.0792 |
| Laptop 5 | Rayhan (James) | $0.1209 | $0.1678 | -$0.0469 |
| Laptop 6 | Rafi (Kobe) | $0.0648 | $0.1683 | -$0.1035 |
| **Total** | | **$0.8105** | **$0.8105** | $0.0000 |

*Kredit* = nilai VM yang berjalan di mesin itu. *Tagihan* = nilai VM yang dipakai pekerjaan pemiliknya. Saldo positif berarti mesin itu menyumbang lebih banyak daripada yang dipakai pemiliknya.

## 4. Aturan "dipakai oleh"

| VM | Dipakai oleh | Bukti | Status |
|---|---|---|---|
| 5 VM tenant `paas` (`ctr-paas-1..4`, `paas-db1`), 29.50 jam | dibagi rata 5 orang (5.90 jam/orang) | PaaS dan SaaS adalah produk bersama Part 2: CLI (Naruto, Davin), IaC dan pipeline (Davin), router dan scaling (Rafi), aplikasi SaaS (Afel), metering (Rayhan) | aturan tim |
| `ctr-pelangga-1` (tenant `pelanggan1`) | Rayhan | `evidence/ev-d2-acceptance.md`: pelanggan pada uji D2 adalah Rayhan | pasti |
| `uji-d1` | Davin | VM uji Fase 1/D1; team log 20 Des: Romeo menghapusnya karena "bukti D1 sudah ada" | pasti |
| `cs-1` | Davin | `provider/runbook.md`, *Test record* D 18 Des | pasti |
| `punya-consumer-1` | Davin | dibuat 17 Des 13.13 WIB di laptop 2, 9 menit sebelum Romeo mencatat "uji runbook D: mulai" | **perlu konfirmasi** |
| `ctr-uji-1`, 14–16 Des (1.50 jam) | Naruto | team log 14 Des: Sasuke `logs tail ctr-uji-1`, 24 menit setelah VM dibuat | pasti |
| `ctr-uji-1`, 19 Des (1.75 jam), dan `ctr-uji-2` di hv301 (1.18 jam) | Rafi | `evidence/router-uji.txt` (uji router Fase 6 di tenant `uji`, router `coba-rt` di `ctr-uji-1`); kobe-log 19 Des 18.21: kuota `uji` dinaikkan untuk "Fase 6 uji router", 5 menit sebelum `ctr-uji-2` dibuat | pasti |
| `ctr-uji-1`, 20 Des (5.25 jam), dan `ctr-uji-2` di hv502 (0.15 jam) | Naruto | `ctr-uji-2` dibuat ulang 20 Des 13.37 WIB, 7 menit sebelum commit Naruto "support idempotent deploy and rolling updates"; `ctr-uji-1` menyala lagi bersama laptop 4 | **perlu konfirmasi** |

Kalau 5.25 jam `ctr-uji-1` pada 20 Des ternyata sisa uji router Rafi, maka selisih laptop 4 menjadi +8.78 dan laptop 6 menjadi -10.84. Kesimpulan di bagian 5 tidak berubah.

## 5. Adilkah?

**Tidak sepenuhnya adil, tetapi selisihnya kecil dan penyebabnya bisa dijelaskan.**

1. **Beban paling berat ada di laptop 4 (Naruto).** Laptop 4 menampung 37% dari semua VM-hours, padahal hanya punya 17% spoke. Isinya `ctr-paas-2` (container host SaaS yang menyala sepanjang 20 Des, 7.83 jam) dan `ctr-uji-1` (8.50 jam). Laptop 4 satu-satunya laptop yang menyumbang lebih banyak daripada yang dipakai pemiliknya (+3.53).
2. **Laptop 2 (Davin) paling longgar dibanding kapasitasnya.** RAM-nya 24 GB dan punya 3 spoke (25% kapasitas), tetapi hanya menampung 14%. Scheduler `perlaptop` menyebar VM satu tenant ke laptop berbeda dan memilih node menurut RAM bebas, tetapi tidak menimbang berapa banyak yang sudah disumbangkan tiap laptop.
3. **Laptop 3 (Afel) dan laptop 6 (Rafi) adalah pemakai bersih** (-4.15 dan -5.59). Laptop 3 hanya punya 1 spoke. `ctr-paas-4` hanya sekitar 3 jam di laptop 6 sebelum dipindah ke laptop 5. Rafi juga paling banyak memakai VM uji (uji router dan scaling) selain bagian PaaS.
4. **PC lab menanggung 23% VM-hours ditambah semua layanan pusat** (hub, cloud API, portal, meter, layanan container). Layanan pusat itu tidak terhitung sebagai VM-hours. Ini disengaja: VM yang harus selalu hidup (`ctr-paas-1`, lalu `paas-db1`) ditaruh di mesin yang tidak pernah dicabut. Beban ini milik kelompok, bukan milik satu orang.
5. **Dua pertiga pemakaian (29.50 dari 43.84 jam) adalah PaaS/SaaS bersama.** Pemakaian pribadi lainnya adalah VM uji, dan hampir semuanya kecil, kecuali `ctr-uji-1` yang tetap menyala sekitar 5 jam pada 20 Des. VM uji yang lupa dihapus membebani laptop yang kebetulan menampungnya.
6. **Dalam uang, selisih terbesar hanya sekitar $0.10** (laptop 6). Ketidakadilannya nyata dalam jam dan beban laptop, tetapi kecil dalam biaya karena harga katalog rendah.

**Penyebab utama ketidakmerataan:**
- VM tetap berada di node tempat ia pertama ditaruh; tidak ada penyeimbangan ulang.
- Laptop yang sedang offline saat VM dibuat tidak mendapat bagian.
- Kapasitas yang disumbangkan tidak ikut dihitung saat memilih laptop.

## 6. Yang akan kami ubah (dan yang dilakukan provider sungguhan)

- **Kredit dan tagihan:** setiap pemilik laptop mendapat kredit sebesar harga VM yang di-host, lalu dikurangi tagihan pemakaiannya (tabel saldo di bagian 3). Provider sungguhan yang memakai mesin pihak lain (misalnya *volunteer computing* atau *marketplace* GPU) membayar penyedia mesin per jam sumber daya.
- **Scheduler menimbang kontribusi:** utamakan laptop yang saldonya paling negatif, atau timbang dengan kapasitas (laptop 24 GB menerima lebih banyak).
- **Batas umur VM uji:** hapus atau matikan VM di tenant `uji` setelah beberapa jam tanpa pemakaian, seperti `scale-down.sh` untuk container host kosong.
- **Ukur RAM-hour, bukan hanya VM-hour:** VM tiny (256 MB) dan medium (1 GB) sekarang dihitung sama per jam.

## 7. Batasan data

- Pembagian jam per node memakai sampel meter setiap 5 menit, sehingga ketelitiannya ±0.08 jam per perpindahan.
- Waktu menyala tiap laptop tidak tercatat, jadi "kapasitas yang disumbangkan" hanya didekati dengan jumlah spoke.
- server04 (host 7) baru bergabung 20 Des 20.43 WIB, di luar periode ini, jadi tidak ada di tabel.

## 8. Rincian per VM dan node

| VM | Tenant | Node | Mesin | Kapan | VM-hour | Dipakai oleh |
|---|---|---|---|---|---:|---|
| `ctr-paas-1` | paas | hv101 | PC lab | 20 Des | 6.53 | PaaS/SaaS (bersama) |
| `uji-d1` | uji | hv101 | PC lab | sebelum meter (13 Des) | 0.25 | Davin |
| `paas-db1` | paas | hv102 | PC lab | 20 Des | 3.19 | PaaS/SaaS (bersama) |
| `cs-1` | uji | hv201 | Laptop 2 | 18 Des | 1.17 | Davin |
| `ctr-paas-1` | paas | hv201 | Laptop 2 | 20 Des | 1.72 | PaaS/SaaS (bersama) |
| `punya-consumer-1` | uji | hv201 | Laptop 2 | 17 Des | 0.17 | Davin |
| `ctr-pelangga-1` | pelanggan1 | hv202 | Laptop 2 | 18 Des | 2.92 | Rayhan |
| `ctr-paas-3` | paas | hv301 | Laptop 3 | 20 Des | 0.57 | PaaS/SaaS (bersama) |
| `ctr-uji-2` | uji | hv301 | Laptop 3 | 19 Des | 1.18 | Rafi |
| `ctr-uji-1` | uji | hv401 | Laptop 4 | 19 Des | 1.75 | Rafi |
| `ctr-uji-1` | uji | hv401 | Laptop 4 | 20 Des | 5.25 | Naruto |
| `ctr-uji-1` | uji | hv401 | Laptop 4 | sebelum meter (14-16 Des) | 1.50 | Naruto |
| `ctr-paas-2` | paas | hv402 | Laptop 4 | 20 Des | 7.83 | PaaS/SaaS (bersama) |
| `ctr-paas-3` | paas | hv501 | Laptop 5 | 20 Des | 4.85 | PaaS/SaaS (bersama) |
| `ctr-paas-4` | paas | hv501 | Laptop 5 | 20 Des | 0.51 | PaaS/SaaS (bersama) |
| `ctr-uji-2` | uji | hv502 | Laptop 5 | 20 Des | 0.15 | Naruto |
| `paas-db1` | paas | hv502 | Laptop 5 | 20 Des | 1.06 | PaaS/SaaS (bersama) |
| `ctr-paas-4` | paas | hv601 | Laptop 6 | 20 Des | 3.24 | PaaS/SaaS (bersama) |

