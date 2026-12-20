#!/usr/bin/env python3
# Metrik command vdc_meter.py (kind amount): request tiap aplikasi PaaS sejak putaran lalu.
# Sumber: penghitung router <app>-rt (nginx stub_status, baris 3 angka ke-3), dibaca lewat
# alamat container host-nya (PC lab merutekan subnet tenant lewat hub).
# Router dibuat ulang saat scale/heal (router.py versi C) -> penghitung mulai dari 0 lagi:
# router baru (kolom "created" berubah) atau angka turun dihitung dari 0.
# Putaran pertama hanya mencatat. Router yang tidak menjawab dilewati; kalau tidak satu pun
# terbaca, keluar dengan kode 1 supaya log meter menampilkan alasannya.
# Keluaran: TENANT app:<app> JUMLAH_REQUEST
import json, os, sys, urllib.request

ADDON = os.environ.get("VDC_CONTAINERS", "http://127.0.0.1:8091") + "/addon/containers"
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATE = os.environ.get("PAAS_METER_STATE", os.path.join(HERE, "state", "paas-requests.json"))


def get(url, headers=None):
    req = urllib.request.Request(url, headers=headers or {})
    with urllib.request.urlopen(req, timeout=10) as r:
        return r.read().decode()


try:
    rows = json.loads(get(ADDON, {"Authorization": "Bearer " + os.environ["VDC_TOKEN"]}))
except Exception as e:
    sys.exit("paas_requests: daftar container tidak terbaca: %s" % e)
try:
    with open(STATE) as f:
        last = json.load(f)
except (OSError, ValueError):
    last = {}

failed, read = [], 0
for c in rows:
    if c.get("status") != "running" or not c["name"].endswith("-rt"):
        continue
    app, key = c["name"][:-3], c["tenant"] + "/" + c["name"][:-3]
    ports = c.get("ports") or []
    p = next((p for p in ports if p.get("port") == 80), ports[0] if ports else None)
    if not (c.get("address") and p and p.get("host_port")):
        continue
    try:
        text = get("http://%s:%s/nginx_status" % (c["address"], p["host_port"]))
        now = int(text.splitlines()[2].split()[2])
    except Exception as e:
        failed.append("%s tidak terbaca: %s" % (c["name"], e))
        continue
    read += 1
    old = last.get(key)
    if old is not None:
        same = old.get("created") == c.get("created") and now >= old["count"]
        used = now - old["count"] if same else now
        if used > 0:
            print(c["tenant"], "app:" + app, used)
    last[key] = {"created": c.get("created"), "count": now}

if not os.environ.get("METER_DRY"):
    os.makedirs(os.path.dirname(STATE), exist_ok=True)
    with open(STATE + ".tmp", "w") as f:
        json.dump(last, f)
    os.replace(STATE + ".tmp", STATE)
if failed:
    print("paas_requests: " + "; ".join(failed), file=sys.stderr)
    if not read:
        sys.exit(1)
