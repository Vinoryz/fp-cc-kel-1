# Rencana host-ID dan alamat (kel-1)

Hub tetap di PC lab (host 1, tidak pernah dicabut). Semua laptop adalah spoke dan bergabung lewat
WireGuard ke `<lab-pc>` UDP 45820 (laptop tidak punya port Ethernet; cara ini didukung kit,
README-remote-autostart.md). Setiap spoke memakai 2 GB RAM (`SPOKE_MEM=2048`), sekitar 1,5 GB untuk guest.

| Mesin | Pemilik | Host ID | Underlay (br-under) | Tunnel WG | Spoke | Alamat spoke |
| --- | --- | --- | --- | --- | --- | --- |
| `<lab-pc>` | Romeo | 1 (main) | 10.20.1.1 | 10.19.0.1 | hub VM 10.20.0.2, hv101, hv102 | 10.20.1.101–102 |
| `<laptop-2>` | Romeo | 2 | 10.20.2.1 | 10.19.0.2 | hv201, hv202, hv203 | 10.20.2.101–103 |
| `<laptop-3>` | Afel | 3 | 10.20.3.1 | 10.19.0.3 | hv301 | 10.20.3.101 |
| `<laptop-4>` | Sasuke | 4 | 10.20.4.1 | 10.19.0.4 | hv401, hv402 | 10.20.4.101–102 |
| `<laptop-5>` | James | 5 | 10.20.5.1 | 10.19.0.5 | hv501, hv502 | 10.20.5.101–102 |
| `<laptop-6>` | Kobe | 6 | 10.20.6.1 | 10.19.0.6 | hv601, hv602 | 10.20.6.101–102 |

## Catatan

- Hub VM tidak menerima guest (`HUB_SCHEDULABLE=no`).
- PC lab punya dua spoke: hv101 untuk `ctr-paas-1` (router SaaS di mesin yang tidak dicabut), hv102
  (ditambah 20 Des) untuk `paas-db1`. Scheduler `perlaptop` mengarahkan VM `*-db` / `*-db1` ke host 1.
- Laptop 2 punya tiga spoke karena RAM-nya 24 GB; laptop lain 8 GB, maksimal dua spoke.
- Laptop 2 sempat dilepas dan digabung ulang saat uji runbook (18 Des): hv201 dihapus, lalu kit membuat hv202.
- Subnet tenant: `uji` 10.100.20.0/24, `pelanggan1` 10.101.20.0/24, `paas` 10.102.20.0/24.
