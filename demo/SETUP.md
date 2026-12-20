# Setting up the demo scripts (kel-1)

How to get the `demo/` scripts onto each machine, what each machine needs first, and how to check it works.
Do this once per machine. After that, before every rehearsal or recording, only the "Daily use" section applies.

## 1. Which machine runs what

| Machine | Who | Scripts used there |
| --- | --- | --- |
| **Lab PC** (`server01`, via `ssh labpc`) | Romeo (or any account with `sudo`) | `labpc-check.sh` |
| **Campus PC** (`server03`, account `runner-kel-1`) | whoever records | `env.sh`, `preflight.sh`, `d3-check.sh`, `watch-saas.sh`, `pick-laptop.sh`, `evidence.sh` |
| **Your laptop** | everyone | `env.sh`, `preflight.sh`, `evidence.sh` (optional; the recording is done from the campus PC) |

The campus PC is the one outside the cluster: the demo, the load test and the GitHub runner run there.

## 2. Prerequisites

### Everyone, before anything

- [ ] You can reach the lab PC: on campus Wi-Fi/LAN, or connected to the ITS VPN.
- [ ] You know the **`paas-admin` password** (ask Sasuke privately; never in the group chat).
- [ ] The machine you'll record from is in `EDGE_ALLOW` (Ronaldo/Romeo). Check: `curl -s -o /dev/null -w '%{http_code}\n' http://<lab-pc>:36100/docs` prints `200`.

### Lab PC

| Needed | Check | If missing |
| --- | --- | --- |
| account with `sudo` | `sudo -v && echo ok` | ask the lab staff |
| the repo clone at `/opt/fp-kel-1/fp-cc-kel-1`, on branch `main` | `git -C /opt/fp-kel-1/fp-cc-kel-1 status -sb` | — |
| the kit at `/opt/fp-kel-1/cloud2023/vdc-cluster` | `ls /opt/fp-kel-1/cloud2023/vdc-cluster/cluster.sh` | if it lives elsewhere, run the script with `KIT=<path>` |
| `awk`, `systemctl` | already there on Ubuntu | — |

**In the lab PC clone, only ever `git pull` on `main`.** No `checkout`, `stash`, `reset --hard` or `add -A`: `provider/state/meter.db` there is the live meter data.

### Campus PC and laptops

| Needed | Check | Install (Ubuntu) |
| --- | --- | --- |
| `git`, `curl`, `jq`, `python3` | `git --version; jq --version; python3 --version` | `sudo apt install -y git curl jq python3 python3-pip` |
| Python `requests` (the `paas` CLI) | `python3 -c 'import requests'` | `python3 -m pip install --user --break-system-packages requests` |
| `ab` (load test, campus PC only) | `which ab` | `sudo apt install -y apache2-utils` |
| `matplotlib` (graph, campus PC only) | `python3 -c 'import matplotlib'` | `python3 -m pip install --user --break-system-packages matplotlib` |
| `tmux` (several windows, campus PC) | `which tmux` | `sudo apt install -y tmux` |
| `shuf` (pick-laptop) | `which shuf` | part of coreutils, already there |

No `sudo` on the campus PC account? Everything except `ab` and `tmux` installs with `--user`. Ask someone with `sudo` on that PC for those two.

## 3. Getting the scripts

The scripts live in the repo under `demo/`. Get them with git:

```bash
# CAMPUS PC (first time)
git clone https://github.com/Vinoryz/fp-cc-kel-1.git ~/fp-cc-kel-1
# CAMPUS PC / LAPTOP (later)
cd <your clone> && git pull --rebase --autostash
# LAB PC
cd /opt/fp-kel-1/fp-cc-kel-1 && git pull
```

Then make them executable once (git keeps the bit, but just in case):

```bash
chmod +x demo/*.sh
ls demo/
```

Expected: `README.md SETUP.md d3-check.sh env.sh evidence.sh labpc-check.sh pick-laptop.sh preflight.sh watch-saas.sh`.

**The CLI keeps a record of each app in `paas/.state/` of the checkout it runs from.** Run `paas heal saas`, `paas scale` and the like from **one** checkout (the campus PC's), so its record stays current. If another checkout's record is out of date: `mv paas/.state paas/.state.lama`, and the CLI rebuilds it from the API.

## 4. First check on each machine

### Lab PC

```bash
ssh labpc
bash /opt/fp-kel-1/fp-cc-kel-1/demo/labpc-check.sh
```

It asks for your `sudo` password once, then ends with `Result: N FAIL, M WARN`. `0 FAIL` = ready.

### Campus PC / laptop

```bash
cd ~/fp-cc-kel-1                 # laptop: your clone, e.g. ~/Kuliah/cc/fp-cc-kel-1
source demo/env.sh               # asks the lab PC address (unless the labpc ssh alias exists), the account (Enter = paas-admin) and the password
demo/preflight.sh
```

`env.sh` must be **sourced** (`source demo/env.sh`), not run with `bash`, or the settings vanish when it ends. It prints `OK: logged in as paas-admin`. Then `preflight.sh` ends with `Result: N FAIL, M WARN`.

Optional, takes a few minutes and creates/deletes a test app:

```bash
demo/d3-check.sh                 # OK /health 200, OK second deploy unchanged, then deletes the app
```

## 5. Daily use (before every rehearsal or recording)

```bash
# LAB PC
bash /opt/fp-kel-1/fp-cc-kel-1/demo/labpc-check.sh
# CAMPUS PC, in every new terminal window
cd ~/fp-cc-kel-1 && git pull && source demo/env.sh
demo/preflight.sh
```

Both `0 FAIL`, then in the browser: runner `server03` Idle (Settings → Actions → Runners), top `saas` run green (Actions).

During the laptop pull (campus PC):

```bash
demo/pick-laptop.sh                          # on camera; or pick-laptop.sh 3 5 6 for only some laptops
demo/watch-saas.sh evidence/laptop-pull.log  # Ctrl-C prints the longest outage
```

Saving evidence from any command:

```bash
demo/evidence.sh d1-hubctl-nodes.txt sudo /opt/fp-kel-1/cloud2023/vdc-cluster/cluster.sh hubctl nodes   # on the lab PC
demo/evidence.sh d3-iac-run2.txt ./paas/iac/deploy-app.sh iac-coba "$(paas image saas)" 2              # on the campus PC
```

Evidence made on the lab PC or the campus PC is pushed **from a laptop** (those clones have no GitHub login): copy the file to your laptop (`scp`), then `git add` / `commit` / `push` there.

## 6. When something goes wrong

| Message | Cause | Fix |
| --- | --- | --- |
| `use: source demo/env.sh` | ran `bash demo/env.sh` | `source demo/env.sh` |
| `run: source demo/env.sh` | new terminal window, not set up | `source demo/env.sh` in this window |
| `FAIL: login as paas-admin refused` | wrong password | run `source demo/env.sh` again |
| `WARN: .../docs does not answer 200` | no VPN / campus network, or PC not in `EDGE_ALLOW` | connect, or ask to add the subnet to `EDGE_ALLOW` |
| `paas list has no app 'saas'` | the checkout doesn't know the app | `mv paas/.state paas/.state.lama`, then run again |
| `ModuleNotFoundError: requests` | Python `requests` missing | `python3 -m pip install --user --break-system-packages requests` |
| `labpc-check.sh`: `needs sudo` | account without `sudo` | run it as Romeo (`kel-1-davin`) |
| `NotReady: hvN0x` | that laptop slept or lost its network | on that laptop: `cd ~/vdc-cluster && sudo ./cluster.sh boot` |
| `container job(s) still 'started'` | a new container host stuck pulling an image | wait until it fails by itself (up to ~20 min), then `paas delete <app>` |
| `d3-check.sh`: `already exists` | an earlier run or a teammate left the app | `paas delete d3-check`, or `APP=d3-check2 demo/d3-check.sh` |
