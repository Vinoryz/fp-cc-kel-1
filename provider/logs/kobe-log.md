| tanggal | siapa | perintah | alasan |
|---|---|---|---|
| 2026-12-13 15:03 | Kobe | cluster.sh host init 6 --wg <lab-pc> | laptop-6 join lewat WireGuard |
| 2026-12-13 15:03 | Kobe | cluster.sh net-up | tunnel WireGuard + br-under laptop-6 |
| 2026-12-13 15:04 | Kobe | cluster.sh spoke add 2 | spoke hv601 hv602 |
| 2026-12-13 15:05 | Kobe | cluster.sh autostart on | laptop-6 pulih sendiri setelah reboot |
| 2026-12-19 18:21 | Kobe | PUT quota uji 4/8/4096/40 (paas tetap 8/16/8192/100) | Fase 6 uji router, izin Davin |
