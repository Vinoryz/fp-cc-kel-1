# demo/ - scripts for checking and recording the demo

Setup and prerequisites: see `SETUP.md`.

All scripts are read-only checks except `d3-check.sh` (creates a test app and always deletes it).
None of them writes a password or token to disk.

| Script | Where | What it does |
| --- | --- | --- |
| `source demo/env.sh` | laptop / campus PC | sets `LAB`, `API`, `ADDON`, `VDC_*`, logs in, defines `paas` and `sensor`. Once per terminal window |
| `demo/labpc-check.sh` | **lab PC** (`ssh labpc`) | nodes Ready, handshakes, cloud/edge/services, `paas-db1` on the lab PC, `ctr-paas` spread, free spoke RAM |
| `demo/preflight.sh [--isolasi]` | campus PC | API/portal, `saas` replicas + router + `/ready`, replicas on different hosts, leftover apps, stuck jobs, tools |
| `demo/d3-check.sh` | campus PC | D3 rehearsal: fresh app, 2 replicas, `/health`, second deploy `unchanged`, delete |
| `demo/watch-saas.sh [log]` | campus PC | laptop pull: one line per second (code + replica), outage length when it ends |
| `demo/pick-laptop.sh [hosts]` | anywhere | picks the laptop to pull at random, on camera |
| `demo/evidence.sh <file> <cmd...>` | anywhere | runs a command, saves output to `evidence/<file>` with IPs hidden |

## Before recording (15 minutes)

```bash
# LAB PC
bash /opt/fp-kel-1/fp-cc-kel-1/demo/labpc-check.sh
# CAMPUS PC, in the repo
source demo/env.sh            # paas-admin
demo/preflight.sh
```

Both must end with `0 FAIL`. Then check in the browser: runner `server03` Idle, top `saas` run green.

## During the laptop pull

```bash
demo/pick-laptop.sh                         # on camera
demo/watch-saas.sh evidence/laptop-pull.log # leave running; Ctrl-C prints the longest outage
```
If it shows DOWN: `paas heal saas` from the checkout that holds the SaaS record (runbook D).
