| tanggal | siapa | perintah | alasan |
|---|---|---|---|
| 2026-12-13 15:03 | Kobe | cluster.sh host init 6 --wg <lab-pc> | laptop-6 join lewat WireGuard |
| 2026-12-13 15:03 | Kobe | cluster.sh net-up | tunnel WireGuard + br-under laptop-6 |
| 2026-12-13 15:04 | Kobe | cluster.sh spoke add 2 | spoke hv601 hv602 |
| 2026-12-13 15:05 | Kobe | cluster.sh autostart on | laptop-6 pulih sendiri setelah reboot |
| 2026-12-16 12:20 | Kobe | cluster.sh sched install /home/kel-1-rafi/perlaptop.sh | pasang plug-in perlaptop |
| 2026-12-16 12:24 | Kobe | cluster.sh hubctl tenant set uji policy perlaptop | coba perlaptop di tenant uji (shadow) |
| 2026-12-16 12:57 | Kobe | sed cluster.conf SCHED_DEFAULT=perlaptop | perlaptop jadi default |
| 2026-12-16 12:57 | Kobe | cluster.sh update hub | terapkan SCHED_DEFAULT=perlaptop ke hub |
| 2026-12-16 12:57 | Kobe | cluster.sh sched mode active | scheduler benar-benar menempatkan VM |
| 2026-12-16 12:58 | Kobe | systemctl: vdc-containers --max-hosts 6 | batas container host per tenant |
| 2026-12-19 18:21 | Kobe | PUT quota uji 4/8/4096/40 (paas tetap 8/16/8192/100) | Fase 6 uji router, izin Davin |
| 2026-12-20 10:00 | Kobe | Fase 6 L6: router paas dari PC kampus, LB notes-1/notes-3 21/19, scale 2->1 (router-paas.txt) | - |
| 2026-12-20 12:20 | Kobe | Fase 6 L8: sebaran 3 host (hv101/hv402/hv501), heal router di port 47100 tetap | - |
| 2026-12-20 13:40 | Kobe | Fase 7 L2: uji scaler di tenant uji (naik 1->2, turun 2->1), temuan bug --direct | - |
| 2026-12-20 16:00 | Kobe | Fase 7 L5: R~200 rps, up 100 down 20, router proxy_read_timeout + max_fails=3 | - |
| 2026-12-20 16:45 | Kobe | Fase 7 L6: percobaan 1 (c=50) gagal 502; percobaan 2 (c=20) replika 2->3->4->2, host 4->2 | - |
| 2026-12-20 17:25 | Kobe | Fase 7 L7: grafik + log push (cab2e67); USAGE_TOKEN dipasang atas nama R3 | - |
