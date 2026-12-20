| Waktu | Kode | Perintah | Alasan |
|---|---|---|---|
| 2026-12-13 15:35 | Ronaldo | scp kel-1-afel@<lab-pc>:vdc-host-pc3.tar ~/ ; tar xf ~/vdc-host-pc3.tar -C ~/vdc-cluster | ambil bundle host 3 (dicatat belakangan, ±15.00) |
| 2026-12-13 15:35 | Ronaldo | cluster.sh host init 3 --wg <lab-pc> | join host 3 lewat WireGuard (±15.00) |
| 2026-12-13 15:35 | Ronaldo | cluster.sh net-up | fopen: Permission denied, handshake never (±15.05) |
| 2026-12-13 15:35 | Ronaldo | cluster.sh mtu-check | gagal: hub 10.20.0.2 tidak menjawab ping |
| 2026-12-13 15:35 | Ronaldo | cluster.sh spoke add 1 | dijalankan saat tunnel belum tersambung |
| 2026-12-13 15:35 | Ronaldo | cluster.sh autostart on | service vdc-cluster terpasang |
| 2026-12-13 15:37 | Ronaldo | cluster.sh  | - |
| 2026-12-13 15:38 | Ronaldo | cluster.sh net-up | - |
| 2026-12-13 15:38 | Ronaldo | ^ gagal (exit 1) | - |
| 2026-12-13 15:41 | Ronaldo | cluster.sh net-down | - |
| 2026-12-13 15:41 | Ronaldo | cluster.sh net-up | - |
| 2026-12-13 15:41 | Ronaldo | ^ gagal (exit 1) | - |
| 2026-12-13 15:49 | Ronaldo | cluster.sh  | - |
| 2026-12-13 15:50 | Ronaldo | cluster.sh host init 3 | - |
| 2026-12-13 15:50 | Ronaldo | cluster.sh list | - |
| 2026-12-13 15:50 | Ronaldo | cluster.sh net-up | - |
| 2026-12-13 15:51 | Ronaldo | cluster.sh host show | - |
| 2026-12-13 15:51 | Ronaldo | cluster.sh mtu-check | - |
| 2026-12-13 15:51 | Ronaldo | ^ gagal (exit 1) | - |
| 2026-12-13 15:51 | Ronaldo | cluster.sh autostart on | - |
| 2026-12-13 15:51 | Ronaldo | cluster.sh list | - |
| 2026-12-13 15:52 | Ronaldo | cluster.sh spoke add | - |
| 2026-12-13 15:52 | Ronaldo | ^ gagal (exit 1) | - |
| 2026-12-13 15:52 | Ronaldo | cluster.sh mtu-check | - |
| 2026-12-13 15:52 | Ronaldo | ^ gagal (exit 1) | - |
| 2026-12-13 15:52 | Ronaldo | cluster.sh host 3 | - |
| 2026-12-13 15:52 | Ronaldo | ^ gagal (exit 1) | - |
| 2026-12-13 15:52 | Ronaldo | cluster.sh host init 3 | - |
| 2026-12-13 15:53 | Ronaldo | cluster.sh host init 3 --wg <lab-pc> | - |
| 2026-12-13 15:53 | Ronaldo | cluster.sh net-up | - |
| 2026-12-13 15:53 | Ronaldo | ^ gagal (exit 1) | - |
| 2026-12-13 15:54 | Ronaldo | tambah '/home/afel/vdc-cluster/state/wg/* r,' ke /etc/apparmor.d/local/wg + apparmor_parser -r | AppArmor profil wg menolak baca pc3.key (fopen: Permission denied) |
| 2026-12-13 15:55 | Ronaldo | cluster.sh net-up | - |
| 2026-12-13 15:55 | Ronaldo | cluster.sh host show | - |
| 2026-12-13 15:55 | Ronaldo | cluster.sh mtu-check | - |
| 2026-12-13 15:55 | Ronaldo | cluster.sh spoke add | - |
| 2026-12-18 17:21 | Ronaldo | cluster.sh hubctl vms | - |
| 2026-12-18 17:22 | Ronaldo | cluster.sh list | - |
| 2026-12-18 17:22 | Ronaldo | cluster.sh rm hv301 | - |
| 2026-12-18 17:23 | Ronaldo | cluster.sh autostart off | - |
| 2026-12-18 17:36 | Ronaldo | cluster.sh host init 3 --wg <lab-pc> | - |
| 2026-12-18 17:36 | Ronaldo | cluster.sh net-up | - |
| 2026-12-18 17:36 | Ronaldo | cluster.sh host show | - |
| 2026-12-18 17:36 | Ronaldo | cluster.sh mtu-check | - |
| 2026-12-18 17:36 | Ronaldo | ^ gagal (exit 1) | - |
| 2026-12-18 17:36 | Ronaldo | cluster.sh spoke ad | - |
| 2026-12-18 17:36 | Ronaldo | ^ gagal (exit 1) | - |
| 2026-12-18 17:36 | Ronaldo | cluster.sh spoke add | - |
| 2026-12-18 17:37 | Ronaldo | ^ gagal (exit 1) | - |
| 2026-12-18 17:37 | Ronaldo | cluster.sh host remote list | - |
| 2026-12-18 17:37 | Ronaldo | ^ gagal (exit 1) | - |
| 2026-12-18 17:37 | Ronaldo | cluster.sh list | - |
| 2026-12-18 17:37 | Ronaldo | cluster.sh net-up | - |
| 2026-12-18 17:37 | Ronaldo | cluster.sh host show | - |
| 2026-12-18 17:38 | Ronaldo | cluster.sh mtu-check | - |
| 2026-12-18 17:38 | Ronaldo | ^ gagal (exit 1) | - |
| 2026-12-18 17:41 | Ronaldo | cluster.sh net-down | - |
| 2026-12-18 17:41 | Ronaldo | cluster.sh net-up | - |
| 2026-12-18 17:42 | Ronaldo | cluster.sh host sho | - |
| 2026-12-18 17:42 | Ronaldo | ^ gagal (exit 1) | - |
| 2026-12-18 17:42 | Ronaldo | cluster.sh host show | - |
| 2026-12-18 17:42 | Ronaldo | cluster.sh mtu-check | - |
| 2026-12-18 17:43 | Ronaldo | ^ gagal (exit 1) | - |
| 2026-12-18 17:44 | Ronaldo | cluster.sh net-up | - |
| 2026-12-18 17:44 | Ronaldo | cluster.sh mtu-check | - |
| 2026-12-18 17:44 | Ronaldo | ^ gagal (exit 1) | - |
| 2026-12-18 17:44 | Ronaldo | cluster.sh host init 3 --wg <lab-pc> | - |
| 2026-12-18 17:46 | Ronaldo | cluster.sh  | - |
| 2026-12-18 17:50 | Ronaldo | cluster.sh net-down | - |
| 2026-12-18 17:50 | Ronaldo | cluster.sh shutdown | - |
| 2026-12-18 17:52 | Ronaldo | cluster.sh  | - |
| 2026-12-18 17:52 | Ronaldo | cluster.sh host init 3 --wg <lab-pc> | - |
| 2026-12-18 17:59 | Ronaldo | cluster.sh net-down | - |
| 2026-12-18 18:03 | Ronaldo | cluster.sh host init 3 --wg <lab-pc> | - |
| 2026-12-18 18:03 | Ronaldo | cluster.sh autostart on | - |
| 2026-12-20 17:50 | Ronaldo | 6g: log tidak dipantau langsung saat load test; dicek setelahnya: saas-5 (log utuh) tanpa error aplikasi, log saas-rt/saas-4 ter-reset karena VM ctr-paas-1 di-restart. 502/504 berasal dari router (upstream timeout). Pasca USAGE_TOKEN: ISOLASI OK | - |
