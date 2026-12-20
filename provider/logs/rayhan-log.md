| 2026-12-13 08:17 | Rayhan | cluster.sh host init 5 --wg <lab-pc> | laptop-5 join lewat WireGuard |
| 2026-12-13 08:17 | Rayhan | cluster.sh net-up | tunnel WireGuard dan br-under |
| 2026-12-13 08:17 | Rayhan | cluster.sh spoke add 2 | node hv501 dan hv502 |
| 2026-12-13 08:18 | Rayhan | cluster.sh autostart on | tunnel dan node tahan reboot |
| 2026-12-13 08:39 | Rayhan | cluster.sh list | - |
| 2026-12-13 08:45 | Rayhan | cluster.sh list | - |
| 2026-12-20 04:15 | Rayhan | curl <lab-pc>:47100/nginx_status | Fase 6 langkah 7b: penghitung request dibaca lewat campus port |
| 2026-12-20 10:58 | Rayhan | pasang provider/meter + metrics.json di PC lab (tanpa git pull); /etc/vdc-saas-usage.token; restart vdc-meter dan vdc-portal; vdc_meter.py --report --tenant paas | Fase 7 R4: metrik PaaS/SaaS aktif, laporan meter load test |
| 2026-12-20 12:03 | Rayhan | cadangan meter.db ke /var/backups; data 3 level (meter, add-on) dan ledger (kit usage, hubctl nodes/vms/sched log, vm-rounds) | D4 metering 3 level cocok + data Contribution ledger |
| 2026-12-20 13:43 | Rayhan | server04: host init 7 --wg <lab-pc>, net-up, mtu-check, spoke add 2, autostart on | runbook A diuji oleh bukan penulis |
| 2026-12-20 14:17 | Rayhan | olah contribution ledger: ledger.md + ledger-rincian.csv dari kit-usage, vm-rounds, sched-log | bab 6 laporan |
