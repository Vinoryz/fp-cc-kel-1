#!/usr/bin/env python3
"""plot_scaling.py — grafik scaling dari evidence/scaling.csv (Kelompok 1, Kobe), Fase 7.

    python3 paas/router/plot_scaling.py                       # evidence/scaling.csv -> evidence/scaling.png
    python3 paas/router/plot_scaling.py data.csv out.png --start 120 --stop 300   # tandai jam load test (detik)
"""
import argparse, csv, os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
ap = argparse.ArgumentParser()
ap.add_argument("csv", nargs="?", default=os.path.join(REPO, "evidence", "scaling.csv"))
ap.add_argument("png", nargs="?", default=os.path.join(REPO, "evidence", "scaling.png"))
ap.add_argument("--start", type=float, help="detik mulai load test (sejak baris pertama)")
ap.add_argument("--stop", type=float, help="detik selesai load test")
a = ap.parse_args()

rows = list(csv.DictReader(open(a.csv)))
if not rows:
    raise SystemExit(f"{a.csv} kosong")
t0 = float(rows[0]["waktu"])
t = [float(r["waktu"]) - t0 for r in rows]
rps = [float(r["rps"]) for r in rows]
rep = [int(r["replika"]) for r in rows]
hosts = [int(r["host"]) for r in rows]

fig, ax = plt.subplots(figsize=(10, 5))
ax.plot(t, rps, color="tab:blue", label="request/detik")
ax.set_xlabel("detik sejak mulai")
ax.set_ylabel("request/detik")
if a.start is not None and a.stop is not None:
    ax.axvspan(a.start, a.stop, color="tab:orange", alpha=0.12, label="load test")
b = ax.twinx()
b.step(t, rep, where="post", color="tab:green", label="replika")
b.step(t, hosts, where="post", color="tab:red", linestyle="--", label="container host")
b.set_ylabel("jumlah")
b.set_ylim(0, max(max(rep), max(hosts)) + 1)
h1, l1 = ax.get_legend_handles_labels()
h2, l2 = b.get_legend_handles_labels()
ax.legend(h1 + h2, l1 + l2, loc="upper left")
ax.set_title("Autoscaling SaaS: beban naik, replika dan host naik, lalu turun lagi")
fig.tight_layout()
fig.savefig(a.png, dpi=150)
print(f"grafik: {a.png}  ({len(rows)} titik, {t[-1]:.0f} detik)")
