#!/usr/bin/env python3
"""scaler.py — loop autoscaling replika PaaS (Kelompok 1, R5 Kobe), Fase 7.

Tiap INTERVAL detik: baca total request dari router <APP>-rt (/nginx_status), hitung RPS,
lalu tambah/kurangi replika. Setiap putaran ditulis ke CSV: waktu,rps,replika,host.

Aturan (bisa diubah lewat env / opsi):
  naik  : metrik > UP   selama 2 putaran berturut-turut -> replika+1 (maks MAX)
  turun : metrik < DOWN selama 4 putaran berturut-turut -> replika-1 (min MIN), lalu scale-down.sh
  metrik: --mode total (RPS total, seperti panduan) atau per-replica (RPS / jumlah replika)

Pemakaian (di PC kampus, di dalam tmux):
  export VDC_API=http://<lab-pc>:36100 ADDON=http://<lab-pc>:8080/addon/containers APP=saas
  export VDC_USER=paas-admin; read -rsp 'password: ' VDC_PASS; export VDC_PASS; echo
  python3 paas/router/scaler.py --app saas --up 50 --down 10 --csv evidence/scaling.csv   # lewat CLI paas
  python3 paas/router/scaler.py --app saas --up 50 --down 10 --direct IMAGE  # cadangan tanpa CLI
  python3 paas/router/scaler.py --app saas --dry-run                # hanya mengukur dan mencatat
"""
import argparse, csv, os, re, subprocess, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import router  # noqa: E402

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))


def log(msg):
    print(time.strftime("%H:%M:%S"), msg, flush=True)


def replica_numbers(app, tok, running_only=True):
    out = []
    for c in router.containers(tok):
        if re.fullmatch(rf"{re.escape(app)}-\d+", c.get("name", "")):
            if not running_only or c.get("status") == "running":
                out.append(int(c["name"].rsplit("-", 1)[1]))
    return sorted(out)


def host_count(tok):
    return len(router.call("GET", router.ADDON + "/hosts", tok))


def scale_cli(cmd, app, n):
    full = cmd.format(app=app, n=n)
    log(f"jalankan: {full}")
    r = subprocess.run(full, shell=True)
    return r.returncode == 0


def scale_direct(app, n, image, port, tok):
    """Cadangan tanpa CLI: tambah/hapus replika lewat API add-on, lalu perbarui upstream."""
    have = replica_numbers(app, tok, running_only=False)
    # pakai port yang sama dengan replika yang sudah ada (mis. nginx:alpine = 80, SaaS = 8000)
    old = router.replicas_of(app, tok, running_only=False)
    if old and (old[0].get("ports") or []):
        port = old[0]["ports"][0].get("port", port)
    while len(have) < n:
        nxt = (max(have) + 1) if have else 1
        log(f"tambah {app}-{nxt}")
        body = {"name": f"{app}-{nxt}", "image": image, "ports": [port], "expose": "internal", "mem_mb": 400}
        router.wait_job(router.call("POST", router.ADDON, tok, body), tok)
        have = replica_numbers(app, tok, running_only=False)
    while len(have) > n:
        log(f"hapus {app}-{have[-1]}")
        router.wait_job(router.call("DELETE", f"{router.ADDON}/{app}-{have[-1]}", tok), tok)
        have = replica_numbers(app, tok, running_only=False)
    router.update_upstream(app, tok, port)
    return True


def run_scale_down(tok):
    script = os.path.join(REPO, "provider", "scale-down.sh")
    env = dict(os.environ, ADDON=router.ADDON, T=tok)
    log("jalankan provider/scale-down.sh")
    try:
        subprocess.run([script], env=env)
    except OSError as e:
        log(f"scale-down.sh tidak bisa dijalankan: {e}")


def main():
    ap = argparse.ArgumentParser(description="loop autoscaling replika PaaS")
    ap.add_argument("--app", required=True, help="nama app, mis. saas")
    ap.add_argument("--up", type=float, default=float(os.environ.get("UP", 50)), help="ambang atas")
    ap.add_argument("--down", type=float, default=float(os.environ.get("DOWN", 10)), help="ambang bawah")
    ap.add_argument("--min", type=int, default=2)
    ap.add_argument("--max", type=int, default=4)
    ap.add_argument("--interval", type=int, default=15)
    ap.add_argument("--up-rounds", type=int, default=2)
    ap.add_argument("--down-rounds", type=int, default=4)
    ap.add_argument("--mode", choices=["total", "per-replica"], default="total")
    ap.add_argument("--csv", default=os.path.join(REPO, "evidence", "scaling.csv"))
    ap.add_argument("--cmd", default="paas scale {app} {n}", help="perintah scale CLI")
    ap.add_argument("--direct", metavar="IMAGE", help="scale lewat API add-on (tanpa CLI) dengan image ini")
    ap.add_argument("--port", type=int, default=router.APP_PORT, help="port app di replika baru (--direct; bawaan 8000, atau port replika yang ada)")
    ap.add_argument("--dry-run", action="store_true", help="ukur dan catat saja, tanpa scaling")
    ap.add_argument("--rounds", type=int, default=0, help="berhenti setelah N putaran (0 = terus)")
    a = ap.parse_args()
    if not router.ADDON:
        sys.exit("set dulu: export ADDON=http://<lab-pc>:8080/addon/containers")

    tok, t_login = router.token(), time.time()
    os.makedirs(os.path.dirname(a.csv), exist_ok=True)
    out = open(a.csv, "a", newline="")
    w = csv.writer(out)
    if out.tell() == 0:
        w.writerow(["waktu", "rps", "replika", "host"])
    log(f"mulai: app={a.app} mode={a.mode} up>{a.up} x{a.up_rounds} down<{a.down} x{a.down_rounds} "
        f"replika {a.min}-{a.max} interval {a.interval}s csv={a.csv}" + (" DRY-RUN" if a.dry_run else ""))

    last, up_n, down_n, i = None, 0, 0, 0
    while True:
        i += 1
        try:
            if os.environ.get("VDC_USER") and time.time() - t_login > 3600:
                tok, t_login = router.token(), time.time()
            total = router.read_requests(a.app, tok)
            if last is None or total < last:          # putaran pertama, atau router dibuat ulang
                rps = 0.0
            else:
                rps = (total - last) / a.interval
            last = total
            rep = len(replica_numbers(a.app, tok))
            hosts = host_count(tok)
        except router.RouterError as e:
            log(f"ERROR baca: {e}")
            time.sleep(a.interval)
            continue

        w.writerow([int(time.time()), round(rps, 1), rep, hosts]); out.flush()
        metric = rps / rep if (a.mode == "per-replica" and rep) else rps
        up_n = up_n + 1 if metric > a.up else 0
        down_n = down_n + 1 if metric < a.down else 0
        log(f"rps={rps:.1f} metrik={metric:.1f} replika={rep} host={hosts} naik={up_n}/{a.up_rounds} turun={down_n}/{a.down_rounds}")

        if not a.dry_run:
            try:
                if up_n >= a.up_rounds and rep < a.max:
                    ok = (scale_direct(a.app, rep + 1, a.direct, a.port, tok) if a.direct
                          else scale_cli(a.cmd, a.app, rep + 1))
                    log(f"NAIK ke {rep + 1} replika" + ("" if ok else " (GAGAL)"))
                    up_n = 0
                elif down_n >= a.down_rounds and rep > a.min:
                    ok = (scale_direct(a.app, rep - 1, a.direct, a.port, tok) if a.direct
                          else scale_cli(a.cmd, a.app, rep - 1))
                    log(f"TURUN ke {rep - 1} replika" + ("" if ok else " (GAGAL)"))
                    down_n = 0
                    run_scale_down(tok)
            except router.RouterError as e:
                log(f"ERROR scaling: {e}")

        if a.rounds and i >= a.rounds:
            break
        time.sleep(a.interval)


if __name__ == "__main__":
    main()
