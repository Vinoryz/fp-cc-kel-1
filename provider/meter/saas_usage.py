#!/usr/bin/env python3
# Metrik command vdc_meter.py (kind amount): request tiap pelanggan SaaS sejak putaran lalu.
# Sumber: GET /internal/usage aplikasi SaaS (Afel), lewat router <app>-rt, dengan USAGE_TOKEN
# dari file (tidak pernah di repo). Angka di sana total sejak awal dan tidak kembali ke 0,
# jadi putaran yang gagal tidak kehilangan apa pun: selisihnya terhitung di putaran berikutnya.
# Putaran pertama hanya mencatat. _anonim = request tanpa login (halaman depan, load test).
# Pakai: saas_usage.py [APP]   (bawaan: saas)    Keluaran: TENANT saas:<pelanggan> JUMLAH_REQUEST
import json, os, sys, urllib.request

APP = sys.argv[1] if len(sys.argv) > 1 else "saas"
ADDON = os.environ.get("VDC_CONTAINERS", "http://127.0.0.1:8091") + "/addon/containers"
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATE = os.environ.get("SAAS_METER_STATE", os.path.join(HERE, "state", "saas-usage.json"))
TOKEN_FILE = os.environ.get("SAAS_USAGE_TOKEN_FILE", "/etc/vdc-saas-usage.token")


def get(url, token):
    req = urllib.request.Request(url, headers={"Authorization": "Bearer " + token})
    with urllib.request.urlopen(req, timeout=15) as r:
        return json.loads(r.read().decode())


try:
    with open(TOKEN_FILE) as f:
        usage_token = f.read().strip()
    rows = get(ADDON, os.environ["VDC_TOKEN"])
    rt = next(c for c in rows if c["name"] == APP + "-rt" and c.get("status") == "running")
    ports = rt.get("ports") or []
    p = next((p for p in ports if p.get("port") == 80), ports[0] if ports else {})
    url = "http://%s:%s/internal/usage" % (rt["address"], p["host_port"])
    now = get(url, usage_token)["requests"]
except StopIteration:
    sys.exit("saas_usage: router %s-rt tidak running" % APP)
except Exception as e:
    sys.exit("saas_usage: %s (HTTP 404 = USAGE_TOKEN salah atau belum diisi di app)" % e)

try:
    with open(STATE) as f:
        last = json.load(f)
except (OSError, ValueError):
    last = None

if last is not None:
    for customer, count in sorted(now.items()):
        before = last.get(customer, 0)
        used = count - before if count >= before else count
        if used > 0:
            print(rt["tenant"], "saas:" + "".join(customer.split()), used)

if not os.environ.get("METER_DRY"):
    os.makedirs(os.path.dirname(STATE), exist_ok=True)
    with open(STATE + ".tmp", "w") as f:
        json.dump(now, f)
    os.replace(STATE + ".tmp", STATE)
