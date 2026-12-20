#!/usr/bin/env python3
# Metrik command untuk vdc_meter.py: satu baris per aplikasi PaaS yang router-nya running.
# Konvensi nama PaaS: router "<app>-rt", replika "<app>-<n>".
# vdc_meter.py menjalankannya tiap putaran dengan VDC_TOKEN (login provider meter).
#   "command": "VDC_CONTAINERS=http://127.0.0.1:8091 python3 /path/lampiran/paas_apps.py apps"      -> app-hours
#   "command": "VDC_CONTAINERS=http://127.0.0.1:8091 python3 /path/lampiran/paas_apps.py replicas"  -> replica-hours
# Keluaran: TENANT NAMA NILAI
import json, os, re, sys, urllib.request
from collections import Counter

what = sys.argv[1] if len(sys.argv) > 1 else "apps"
url = os.environ.get("VDC_CONTAINERS", "http://127.0.0.1:8091") + "/addon/containers"
req = urllib.request.Request(url, headers={"Authorization": "Bearer " + os.environ["VDC_TOKEN"]})
rows = [c for c in json.load(urllib.request.urlopen(req, timeout=60)) if c["status"] == "running"]

routers = {(c["tenant"], c["name"][:-3]) for c in rows if c["name"].endswith("-rt")}
replicas = Counter()
for c in rows:
    m = re.fullmatch(r"(.+)-(\d+)", c["name"])
    if m and (c["tenant"], m.group(1)) in routers:
        replicas[(c["tenant"], m.group(1))] += 1

for tenant, app in sorted(routers):
    value = 1 if what == "apps" else replicas[(tenant, app)]
    print(tenant, "app:" + app, value)
