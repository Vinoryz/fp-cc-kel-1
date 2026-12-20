# Provider Service Catalog

## 1. Virtual Machine (VM)

| Flavor | vCPU | RAM | Disk | Harga per Jam |
|---|---:|---:|---:|---:|
| tiny | 1 | 256 MB | 2 GB | $0.0050 |
| small | 1 | 512 MB | 5 GB | $0.0100 |
| medium | 2 | 1024 MB | 10 GB | $0.0200 |

## 2. Container Service

- Container host menggunakan flavor medium.
- Image container: sesuai image yang tersedia pada container runtime.
- Batas penggunaan memori container: 768 MB per host.

## 3. Default Tenant Quota

| Resource | Kuota |
|---|---:|
| VM | 4 |
| vCPU | 4 |
| RAM | 2048 MB |
| Disk | 40 GB |
| Port | 5 |

Satu container host menggunakan satu VM flavor medium.


## 4. Pricing 
| Layanan | Harga | 
|---|---:| 
| VM dan container host | per jam sesuai flavor (container host = `medium`, $0.0200/jam) | 
| Container vCPU | $0.01 per vCPU per jam (0.5 vCPU = $0.005/jam) | 
| Cloudflare tunnel | $0.01 per tunnel per jam | 
| VM-hours (dicatat meter) | $0 (sudah ditagih per flavor) |
| PaaS app-hours | $0.005 per aplikasi per jam (aplikasi yang router-nya running) |
| PaaS request | $0.01 per 1000 request lewat router aplikasi |
| Request per pelanggan SaaS | $0 (sudah ditagih lewat PaaS request; untuk tagihan SaaS ke pelanggannya) |
Tagihan dihitung setiap 5 menit, hanya untuk yang sedang running.

## 5. Cara mulai (untuk pelanggan) 
1. Provider memberi Anda alamat portal `http://<lab-pc>:8080/`, username, dan password. 
2. Login di portal. Menu kiri berisi layanan tenant Anda. 
3. SSH key: **Access → SSH keys → Add key**, tempel isi `~/.ssh/id_ed25519.pub`. 
4. Container: **Containers → Containers → Run a container**. Isi Name, Image   (mis. `nginx:alpine`), dan Ports (mis. `80`), lalu pilih **Campus ports**. 
5. Container pertama butuh beberapa menit karena container host dibuat dulu.   Alamatnya tampil di kolom **Reach it**: `<lab-pc>:47xxx`. 
6. Tagihan: **Billing → Overview / Reports / Invoices**, diperbarui tiap 5 menit.   Daftar harga lengkap: **Billing → Pricing**. 
7. Batas: kuota di bagian 3; satu container host = satu VM `medium`.
