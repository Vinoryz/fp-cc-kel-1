# Provider runbook (kel-1)

Owner: Romeo (DC operations). Anyone on the team must be able to follow this without help.

## Conventions

- Run on **lab PC** = `ssh labpc`, then the commands below. On **laptop** = on the laptop that owns host `N`.
- Lab PC paths:
  - `KIT=/opt/fp-kel-1/cloud2023/vdc-cluster`
  - `REPO=/opt/fp-kel-1/fp-cc-kel-1`
- On the lab PC, run every cluster command through `vdc` with a reason. Example: `WHY="..." vdc hubctl nodes`. This adds the line to `provider/teamlog.md` automatically.
- On a laptop, use `sudo ./cluster.sh ...` from `~/vdc-cluster`, then add the line to `provider/teamlog.md` by hand.
- Only one person changes the cluster at a time. Say so in the group chat before you start.
- Host IDs: Romeo 2, Ronaldo 3, Sasuke 4, James 5, Kobe 6. Host `N` has spokes `hvN01` and `hvN02`. All laptops join over WireGuard.
- Never write real IP addresses here or in the log. Use `<lab-pc>`, `<laptop-N>`.

---

## A. Add a laptop (host N)

**Requires:** the laptop passes the Phase 0 checklist (nested KVM, packages, sleep off) and `ssh labpc` works from it.

1. **Lab PC:** make a WireGuard bundle for host N and put it in the owner's home folder.
   ```bash
   cd $KIT
   WHY="bundle host N" vdc host export vdc-host-pcN.tar --remote N
   sudo install -m 600 -o kel-1-<nama> vdc-host-pcN.tar /home/kel-1-<nama>/
   sudo rm -f $KIT/vdc-host-pcN.tar
   sudo ufw status | grep -q active && sudo ufw allow 45820/udp
   ```
2. **Laptop:** fetch the bundle and join.
   ```bash
   scp labpc:vdc-host-pcN.tar ~/
   [ -d ~/vdc-cluster ] && mv ~/vdc-cluster ~/vdc-cluster-lama
   mkdir -p ~/vdc-cluster && tar xf ~/vdc-host-pcN.tar -C ~/vdc-cluster && cd ~/vdc-cluster
   sudo ./cluster.sh host init N --wg <lab-pc>
   sudo ./cluster.sh net-up
   sudo ./cluster.sh host show      # handshake: a few seconds ago
   sudo ./cluster.sh mtu-check      # must print ok
   sudo ./cluster.sh spoke add 2
   sudo ./cluster.sh autostart on
   rm ~/vdc-host-pcN.tar
   ```
3. **Check (lab PC):** `vdc host remote list` shows a recent handshake for N. `vdc hubctl nodes` shows `hvN01` and `hvN02` as **Ready**.

**If it fails:**
- `mtu-check` fails → see the troubleshooting table in the Panduan (MTU 1500/1450 on all machines, then rebuild).
- No handshake → UDP 45820 is blocked. Try from campus Wi-Fi instead of the VPN, and check ufw on the lab PC.

---

## B. Remove a laptop (planned)

1. **Lab PC:** list the guests on its spokes.
   ```bash
   vdc hubctl vms | grep -E 'hvN0[12]'
   ```
2. Move the work off it:
   - PaaS or SaaS containers: `paas delete`/`scale` them, or rerun the IaC after step 4.
   - Empty container hosts: run `provider/scale-down.sh`.
   - Test VMs: delete them, e.g. `WHY="lepas host N" vdc hubctl vm del <vm>`.
3. **Laptop:** remove its spokes. This is refused while a spoke still has guests; if so, go back to step 2.
   ```bash
   cd ~/vdc-cluster
   sudo ./cluster.sh rm hvN01
   sudo ./cluster.sh rm hvN02
   sudo ./cluster.sh autostart off
   ```
4. **Lab PC:** remove its WireGuard peer.
   ```bash
   WHY="lepas host N" vdc host remote del N
   ```
5. **Check:** `hvN01` and `hvN02` no longer appear in `vdc hubctl nodes`, and N is gone from `vdc host remote list`.

---

## C. Onboard a tenant

1. Open the portal at `http://<lab-pc>:8080/` and log in as `admin`.
2. Go to **Tenants → Onboard**. Enter the tenant name, admin username and a temporary password, and set the quota from `provider/catalog.md`.
3. Send the customer, privately (not in the group chat): the portal URL, their login, and `provider/catalog.md`.
4. **Check:** log in as the new tenant admin, and confirm the dashboard shows the quota.
5. Log it, e.g. `| date | Romeo | portal: onboard tenant <name> | pelanggan baru |`.

---

## D. Recover after a laptop is lost (unplanned)

Target: the SaaS is answering again within 5 minutes.

1. **Notice (lab PC):**
   ```bash
   vdc hubctl nodes                         # hvN01/hvN02 NotReady
   vdc host remote list                     # no recent handshake for N
   vdc hubctl vms | grep -E 'hvN0[12]'      # what was lost
   ```
   PaaS side: run `paas list` and check which replicas or routers have status `error` or are missing.
2. **Restore the service first.** Don't wait for the laptop.
   - If the router was lost: `paas heal saas`. This recreates it on another host and books the same campus port 47100 again, so the URL doesn't change.
   - If replicas were lost: `paas heal saas`, or rerun the IaC from `paas/iac`: `python3 vdc.py apply -y -f tenant.yaml && ansible-playbook site.yml`.
   - Test from a campus PC: `curl http://<lab-pc>:47100/health`.
3. **Decide about the laptop:**
   - **It comes back** (woke up, network returned): the spokes do **not** rejoin by themselves. Tested 18 Dec: NotReady about 50 s after Wi-Fi went off, and still NotReady after Wi-Fi returned. On the laptop, run:
     ```bash
     cd ~/vdc-cluster && sudo ./cluster.sh boot
     ```
     Then check `hubctl nodes` on the lab PC until the spokes show Ready.
     - VMs on those spokes start again by themselves once the spoke is Ready. Tested 18 Dec: `cs-1` went from `unknown` to `running` at the same moment hv201 went Ready. Confirm with `hubctl vms`. Containers and replicas still go through `paas heal` or the IaC if the PaaS has already replaced them elsewhere.
     - Then run `provider/scale-down.sh` to remove empty container hosts.
   - **It won't come back:**
     ```bash
     WHY="host N hilang" vdc hubctl node del hvN01
     WHY="host N hilang" vdc hubctl node del hvN02
     WHY="host N hilang" vdc host remote del N
     ```
     To bring it back later, use procedure A.
4. **If the laptop is back but a spoke stays NotReady (on the laptop):**
   ```bash
   ip -br link; sudo ./cluster.sh host show; sudo ./cluster.sh list
   sudo ./cluster.sh boot
   ```
5. **Record in the team log:** the time it was lost, how you noticed, the steps taken, the time service was restored, and the duration.

---

## E. Lab PC reboot

Only reboot when the team agrees, and preferably with someone in the lab. If the PC doesn't come back, nobody can fix it remotely.

1. **Before:** announce it in the group chat, and check that no deploy or pipeline is running.
2. **Reboot:** `WHY="reboot PC lab" sudo reboot`, and log the line by hand.
3. **After about 3–5 minutes (`ssh labpc`):**
   ```bash
   cd $KIT
   vdc list                     # hub + hv101 running
   vdc cloud status             # API running
   vdc edge status              # forwarding rules + EDGE_ALLOW present
   systemctl status vdc-portal vdc-containers vdc-meter --no-pager
   vdc host remote list         # laptops' handshakes back
   vdc hubctl nodes             # all Ready
   ```
4. **If the hub isn't reachable (`10.20.0.2 not reachable`):** run `vdc boot`, and check `vdc autostart` is on.
   - **If a service is down:** `sudo systemctl restart <service>`, then check `journalctl -u <service> -n 50`.
   - **If a laptop's spokes stay NotReady:** on that laptop, run `sudo ./cluster.sh boot`.
5. **Check from a campus PC:** `/docs` on port 36100, the portal on port 8080, and one campus port all open.

---

## Test record

| Date | Procedure | Done by (not the author) | Result | What was unclear / fixed |
|---|---|---|---|---|
| 2026-12-18 | D | Romeo | NotReady ~50 s after Wi-Fi off; stayed NotReady after Wi-Fi back; Ready 17:06 only after `boot`; VM cs-1 restarted with the spoke | added: run `boot` after network returns; VMs restart with spoke |
| 2026-12-18 | B | Romeo | hv201 and host 2 removed from both lists | — |
| 2026-12-18 | A | Romeo | rejoined; spoke came back as hv202, Ready | added: re-added laptop gets new spoke names |
| 2026-12-18 | C | Romeo | tenant rbtest created, admin saw quota, deleted | — |
| 2026-12-20 | A | Rayhan | server04 bergabung sebagai host 7 lewat WireGuard; hv701 dan hv702 Ready | tidak ada |
## Masalah yang pernah terjadi

| Gejala | Penyebab | Perbaikan |
| --- | --- | --- |
| laptop mengirim tapi menerima 0 B (`wg show`); di PC lab host-nya `never`, tanpa endpoint | kunci WireGuard laptop tidak cocok dengan yang dicatat PC lab (bundle lama) | `host export vdc-host-pcN.tar --remote N` lagi, gabung ulang dari folder bersih (prosedur A) |
| spoke tetap NotReady setelah jaringan laptop pulih | autostart hanya bekerja saat reboot | di laptop: `sudo ./cluster.sh boot` (prosedur D) |
| laptop yang digabung ulang mendapat nama spoke baru (hv202, bukan hv201) | kit tidak memakai ulang nama | perbarui `host-plan.md` |
| VM yang dihapus di portal masih muncul di `hubctl vms` | hub butuh waktu menyelesaikan penghapusan | tunggu 1–2 menit; kalau API sudah tidak mengenalnya, `hubctl vm del` lalu catat |
| VM `*-db1` jatuh di laptop | spoke PC lab penuh | `spoke add 1` di PC lab, hapus VM, jalankan ulang playbook |
