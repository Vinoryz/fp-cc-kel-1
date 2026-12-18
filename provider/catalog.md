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

Harga VM mengikuti harga per jam pada tabel flavor.
Harga container mengikuti konfigurasi layanan provider.
